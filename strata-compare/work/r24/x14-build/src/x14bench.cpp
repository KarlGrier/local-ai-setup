// x14bench - X14 (PLAN-EXPERIMENTAL-1113): the served engine's CPU expert path as a remote CPU worker would run it,
// on real experts of Qwen3.8-Flash-Next GSQ-RCO IQ3_S, AVX2 only.
//
// A job = 1, 2 or 3 distinct experts of one layer, each with the job's 1 or 2 token rows. The token rows arrive
// already quantized (Q8_K, as the engine's router doorbell writes them for the CPU pool); the job runs
// ExpertPool::run_split_multi_native - the engine's own pool and kernels (branch r23-adaptfetch f381bfdf5): gate/up
// rows with SwiGLU on the workers + the host, the hidden quantization on the host, the down rows on the workers +
// the host. Latency = from the submission (the call) until it returns with every output written.
//
// Everything is preloaded and prefaulted before any timing; the timed region is checked for page faults, swap
// traffic and pages that left RAM (getrusage, /proc/vmstat, VmSwap, mincore over the whole expert arena).
#include "strata/kernels/cpu/pool.hpp"
#include "strata/kernels/cpu/native_expert.hpp"
#include "strata/kernels/cpu/expert.hpp"
#include "strata/kernels/cpu/expert_layout.hpp"
#include "strata/kernels/cpu/iq_avx2.hpp"

#include "ggml.h"
#include "ggml-cpu.h"

#include "build_info.h"

#include <cpuid.h>
#include <fcntl.h>
#include <sched.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <sys/utsname.h>
#include <unistd.h>
#include <immintrin.h>

#include <algorithm>
#include <atomic>
#include <climits>
#include <tuple>
#include <chrono>
#include <cmath>
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <map>
#include <memory>
#include <random>
#include <set>
#include <sstream>
#include <string>
#include <thread>
#include <vector>

extern char** environ;
namespace cpu = strata::kernels::cpu;

namespace {

constexpr const char* kVersion = "x14bench 1.0 (2026-11-13)";
constexpr int H = 2560, FF = 640;
constexpr double kPassUs = 102.0;          // X14 pass line: median single-expert job (about 20 GB/s)
constexpr double kStageTol = 1e-4;         // rel. L2, engine rows vs the float64 reference on the same quantized inputs
constexpr double kE2eTol = 2e-2;           // rel. L2, the whole expert vs a float64 reference with an unquantized hidden

// ---------------------------------------------------------------- output
std::string g_out;
void outf(const char* fmt, ...) {
    char buf[4096];
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(buf, sizeof buf, fmt, ap);
    va_end(ap);
    g_out += buf;
    std::fputs(buf, stdout);
    std::fflush(stdout);
}
std::string g_out_path;
void flush_out() {
    if (g_out_path.empty()) return;
    const std::string tmp = g_out_path + ".partial";
    if (FILE* f = std::fopen(tmp.c_str(), "w")) {
        std::fwrite(g_out.data(), 1, g_out.size(), f);
        std::fclose(f);
        std::rename(tmp.c_str(), g_out_path.c_str());
    }
}
[[noreturn]] void die(const char* fmt, ...) {
    char buf[2048];
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(buf, sizeof buf, fmt, ap);
    va_end(ap);
    outf("\nSTOPPED: %s\n", buf);
    flush_out();
    std::exit(3);
}

// ---------------------------------------------------------------- SHA-256
struct Sha256 {
    uint32_t h[8] = {0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19};
    uint8_t buf[64];
    size_t n = 0;
    uint64_t len = 0;
    static uint32_t ror(uint32_t x, int r) { return (x >> r) | (x << (32 - r)); }
    void block(const uint8_t* p) {
        static const uint32_t k[64] = {
            0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5, 0xd807aa98,
            0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174, 0xe49b69c1, 0xefbe4786,
            0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da, 0x983e5152, 0xa831c66d, 0xb00327c8,
            0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967, 0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13,
            0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819,
            0xd6990624, 0xf40e3585, 0x106aa070, 0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a,
            0x5b9cca4f, 0x682e6ff3, 0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7,
            0xc67178f2};
        uint32_t w[64];
        for (int i = 0; i < 16; ++i) w[i] = (uint32_t) p[4 * i] << 24 | (uint32_t) p[4 * i + 1] << 16 | (uint32_t) p[4 * i + 2] << 8 | p[4 * i + 3];
        for (int i = 16; i < 64; ++i) {
            const uint32_t s0 = ror(w[i - 15], 7) ^ ror(w[i - 15], 18) ^ (w[i - 15] >> 3);
            const uint32_t s1 = ror(w[i - 2], 17) ^ ror(w[i - 2], 19) ^ (w[i - 2] >> 10);
            w[i] = w[i - 16] + s0 + w[i - 7] + s1;
        }
        uint32_t a = h[0], b = h[1], c = h[2], d = h[3], e = h[4], f = h[5], g = h[6], hh = h[7];
        for (int i = 0; i < 64; ++i) {
            const uint32_t t1 = hh + (ror(e, 6) ^ ror(e, 11) ^ ror(e, 25)) + ((e & f) ^ (~e & g)) + k[i] + w[i];
            const uint32_t t2 = (ror(a, 2) ^ ror(a, 13) ^ ror(a, 22)) + ((a & b) ^ (a & c) ^ (b & c));
            hh = g; g = f; f = e; e = d + t1; d = c; c = b; b = a; a = t1 + t2;
        }
        h[0] += a; h[1] += b; h[2] += c; h[3] += d; h[4] += e; h[5] += f; h[6] += g; h[7] += hh;
    }
    void update(const void* data, size_t m) {
        const uint8_t* p = (const uint8_t*) data;
        len += m;
        if (n) {
            while (m && n < 64) { buf[n++] = *p++; --m; }
            if (n == 64) { block(buf); n = 0; }
        }
        while (m >= 64) { block(p); p += 64; m -= 64; }
        while (m) { buf[n++] = *p++; --m; }
    }
    std::string hex() {
        const uint64_t bits = len * 8;
        const uint8_t one = 0x80, zero = 0;
        update(&one, 1);
        while (n != 56) update(&zero, 1);
        uint8_t l[8];
        for (int i = 0; i < 8; ++i) l[i] = (uint8_t) (bits >> (56 - 8 * i));
        update(l, 8);
        char s[65];
        for (int i = 0; i < 8; ++i) std::snprintf(s + 8 * i, 9, "%08x", h[i]);
        return s;
    }
};
std::string sha256_file(const std::string& path) {
    const int fd = open(path.c_str(), O_RDONLY);
    if (fd < 0) return "unreadable";
    Sha256 s;
    std::vector<uint8_t> b(1 << 20);
    for (;;) {
        const ssize_t r = read(fd, b.data(), b.size());
        if (r <= 0) break;
        s.update(b.data(), (size_t) r);
    }
    close(fd);
    return s.hex();
}

// ---------------------------------------------------------------- small helpers
std::string slurp(const std::string& path) {
    std::ifstream f(path);
    if (!f) return "";
    std::stringstream ss;
    ss << f.rdbuf();
    std::string s = ss.str();
    while (!s.empty() && (s.back() == '\n' || s.back() == ' ' || s.back() == '\r')) s.pop_back();
    return s;
}
long read_long(const std::string& path, long dflt = -1) {
    const std::string s = slurp(path);
    if (s.empty()) return dflt;
    return std::atol(s.c_str());
}
std::vector<int> parse_cpulist(const std::string& s) {
    std::vector<int> v;
    std::stringstream ss(s);
    std::string part;
    while (std::getline(ss, part, ',')) {
        if (part.empty()) continue;
        const size_t d = part.find('-');
        if (d == std::string::npos) v.push_back(std::atoi(part.c_str()));
        else for (int i = std::atoi(part.substr(0, d).c_str()); i <= std::atoi(part.substr(d + 1).c_str()); ++i) v.push_back(i);
    }
    return v;
}
std::string cpulist(const std::vector<int>& v) {
    std::string s;
    for (size_t i = 0; i < v.size(); ++i) s += (i ? "," : "") + std::to_string(v[i]);
    return s;
}
std::string maskhex(const std::vector<int>& v) {   // taskset-style affinity mask
    int top = 0;
    for (int c : v) top = std::max(top, c);
    std::vector<int> nib((size_t) top / 4 + 1, 0);
    for (int c : v) nib[(size_t) c / 4] |= 1 << (c % 4);
    std::string s = "0x";
    for (size_t i = nib.size(); i-- > 0;) s += "0123456789abcdef"[nib[i]];
    return s;
}
std::vector<std::string> split(const std::string& s, char c) {
    std::vector<std::string> v;
    std::string cur;
    for (char ch : s) {
        if (ch == c) { v.push_back(cur); cur.clear(); }
        else cur += ch;
    }
    v.push_back(cur);
    return v;
}
long meminfo_kb(const char* key) {
    std::ifstream f("/proc/meminfo");
    std::string line;
    const size_t n = std::strlen(key);
    while (std::getline(f, line))
        if (line.compare(0, n, key) == 0 && line.size() > n && line[n] == ':') return std::atol(line.c_str() + n + 1);
    return -1;
}
long status_kb(const char* key) {
    std::ifstream f("/proc/self/status");
    std::string line;
    const size_t n = std::strlen(key);
    while (std::getline(f, line))
        if (line.compare(0, n, key) == 0 && line.size() > n && line[n] == ':') return std::atol(line.c_str() + n + 1);
    return -1;
}
long smaps_kb(const char* key) {
    std::ifstream f("/proc/self/smaps_rollup");
    std::string line;
    const size_t n = std::strlen(key);
    while (std::getline(f, line))
        if (line.compare(0, n, key) == 0 && line.size() > n && line[n] == ':') return std::atol(line.c_str() + n + 1);
    return -1;
}
long vmstat(const char* key) {
    std::ifstream f("/proc/vmstat");
    std::string k;
    long v;
    while (f >> k >> v)
        if (k == key) return v;
    return -1;
}
struct CpuTimes { unsigned long long busy = 0, total = 0; };
CpuTimes proc_stat() {
    CpuTimes t;
    std::ifstream f("/proc/stat");
    std::string cpu;
    unsigned long long v[10] = {};
    f >> cpu;
    for (auto& x : v) f >> x;
    // user nice system idle iowait irq softirq steal guest guest_nice
    t.busy = v[0] + v[1] + v[2] + v[5] + v[6] + v[7];
    t.total = t.busy + v[3] + v[4];
    return t;
}
unsigned long long self_ticks() {
    const std::string s = slurp("/proc/self/stat");
    const size_t p = s.rfind(')');
    if (p == std::string::npos) return 0;
    std::stringstream ss(s.substr(p + 2));
    std::string x;
    unsigned long long ut = 0, st = 0;
    for (int i = 3; i <= 15; ++i) {
        ss >> x;
        if (i == 14) ut = std::strtoull(x.c_str(), nullptr, 10);
        if (i == 15) st = std::strtoull(x.c_str(), nullptr, 10);
    }
    return ut + st;
}
double now_us() {
    return std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now().time_since_epoch()).count();
}
bool pin_self(int cpu_id) {
    cpu_set_t s;
    CPU_ZERO(&s);
    CPU_SET(cpu_id, &s);
    return sched_setaffinity(0, sizeof s, &s) == 0;
}
void set_self_mask(const std::vector<int>& cpus) {
    cpu_set_t s;
    CPU_ZERO(&s);
    for (int c : cpus) CPU_SET(c, &s);
    sched_setaffinity(0, sizeof s, &s);
}
void cpuid(unsigned leaf, unsigned sub, unsigned r[4]) { __cpuid_count(leaf, sub, r[0], r[1], r[2], r[3]); }

// ---------------------------------------------------------------- environment: every engine switch at its default
// The engine reads its STRATA_* switches once (some in static initializers, before main), so a clean environment is set
// by re-executing: no STRATA_* / GGML_* variable from the caller, plus STRATA_FORCE_AVX2=1 (cpu_avx512_ok() false on any
// CPU: the engine's own AVX2 dispatch, as on a CPU without AVX-512).
std::string g_dropped_env;
void clean_env_or_reexec(char** argv) {
    bool need = false;
    std::vector<std::string> keep, dropped;
    bool have_force = false;
    for (char** e = environ; *e; ++e) {
        const std::string s(*e);
        if (s == "STRATA_FORCE_AVX2=1") { have_force = true; keep.push_back(s); continue; }
        if (s.rfind("STRATA_", 0) == 0 || s.rfind("GGML_", 0) == 0) {
            dropped.push_back(s.substr(0, s.find('=')));
            need = true;
            continue;
        }
        keep.push_back(s);
    }
    if (!have_force) { keep.push_back("STRATA_FORCE_AVX2=1"); need = true; }
    if (const char* d = std::getenv("X14_DROPPED_ENV")) g_dropped_env = d;
    if (!need) return;
    std::string list = g_dropped_env;
    for (auto& d : dropped) list += (list.empty() ? "" : ",") + d;
    for (auto& k : keep)
        if (k.rfind("X14_DROPPED_ENV=", 0) == 0) k = "X14_DROPPED_ENV=" + list;
    if (std::getenv("X14_DROPPED_ENV") == nullptr) keep.push_back("X14_DROPPED_ENV=" + list);
    std::vector<char*> envp;
    for (auto& k : keep) envp.push_back(k.data());
    envp.push_back(nullptr);
    execve("/proc/self/exe", argv, envp.data());
    std::fprintf(stderr, "x14bench: re-exec with a clean environment failed (%s); refusing to run with engine switches set\n",
                 std::strerror(errno));
    std::exit(3);
}

// ---------------------------------------------------------------- topology
struct LCpu {
    int cpu = -1, pkg = 0, die = 0, core = -1;
    unsigned type = 0;      // CPUID 0x1A EAX[31:24]: 0x40 Core (P), 0x20 Atom (E), 0 none
    long cap = -1;          // cpu_capacity (sysfs), -1 absent
    int sys = 0;            // 1 = /sys/devices/cpu_core, 2 = /sys/devices/cpu_atom, 0 = neither file
};
struct PCore {
    std::vector<int> threads;   // logical CPUs, ascending
    char kind = '?';            // 'P', 'E' or '?'
};
struct Topo {
    std::vector<int> allowed;
    std::vector<LCpu> cpus;
    std::vector<PCore> cores;   // physical cores, P first (then E, then unknown), each by first logical CPU
    bool hybrid = false, wsl = false, pe_ok = false;
    std::string pe_method, vendor, brand, kernel;
    unsigned family = 0, model = 0, stepping = 0;
};
void classify_topology(Topo& t);
Topo detect_topology() {
    Topo t;
    cpu_set_t s;
    CPU_ZERO(&s);
    sched_getaffinity(0, sizeof s, &s);
    for (int i = 0; i < CPU_SETSIZE; ++i)
        if (CPU_ISSET(i, &s)) t.allowed.push_back(i);
    unsigned r[4];
    cpuid(0, 0, r);
    char v[13] = {};
    std::memcpy(v, &r[1], 4);
    std::memcpy(v + 4, &r[3], 4);
    std::memcpy(v + 8, &r[2], 4);
    t.vendor = v;
    const unsigned max_leaf = r[0];
    cpuid(1, 0, r);
    t.family = ((r[0] >> 8) & 0xf) + (((r[0] >> 8) & 0xf) == 0xf ? ((r[0] >> 20) & 0xff) : 0);
    t.model = ((r[0] >> 4) & 0xf) | (((r[0] >> 16) & 0xf) << 4);
    t.stepping = r[0] & 0xf;
    if (max_leaf >= 7) {
        cpuid(7, 0, r);
        t.hybrid = (r[3] >> 15) & 1u;
    }
    t.brand = cpu::cpu_name();
    struct utsname u;
    if (uname(&u) == 0) t.kernel = std::string(u.sysname) + " " + u.release + " " + u.machine;
    std::string rel = slurp("/proc/sys/kernel/osrelease") + " " + slurp("/proc/version");
    std::transform(rel.begin(), rel.end(), rel.begin(), ::tolower);
    t.wsl = rel.find("microsoft") != std::string::npos || rel.find("wsl") != std::string::npos;
    const std::vector<int> sys_core = parse_cpulist(slurp("/sys/devices/cpu_core/cpus"));
    const std::vector<int> sys_atom = parse_cpulist(slurp("/sys/devices/cpu_atom/cpus"));
    for (int c : t.allowed) {
        LCpu l;
        l.cpu = c;
        const std::string b = "/sys/devices/system/cpu/cpu" + std::to_string(c);
        l.pkg = (int) read_long(b + "/topology/physical_package_id", 0);
        l.die = (int) read_long(b + "/topology/die_id", 0);
        l.core = (int) read_long(b + "/topology/core_id", c);
        l.cap = read_long(b + "/cpu_capacity", -1);
        if (std::find(sys_core.begin(), sys_core.end(), c) != sys_core.end()) l.sys = 1;
        if (std::find(sys_atom.begin(), sys_atom.end(), c) != sys_atom.end()) l.sys = 2;
        if (max_leaf >= 0x1A && pin_self(c)) {
            unsigned q[4];
            cpuid(0x1A, 0, q);
            l.type = q[0] >> 24;
        }
        t.cpus.push_back(l);
    }
    set_self_mask(t.allowed);
    classify_topology(t);
    return t;
}

// P/E classification, how it was verified, and the physical cores (separate from the probing so it can be tested)
void classify_topology(Topo& t) {
    auto kind_of = [&](const LCpu& l) -> char {
        if (t.wsl) return '?';          // a vCPU is not a core: Windows places it
        if (!t.hybrid) return 'P';
        if (l.type == 0x40) return 'P';
        if (l.type == 0x20) return 'E';
        return '?';
    };
    // Intel parts with P- and E-cores (Alder / Raptor / Meteor / Arrow / Lunar Lake), for the WSL message only
    const bool hybrid_model = t.vendor == "GenuineIntel" && t.family == 6 &&
                              (t.model == 0x97 || t.model == 0x9A || t.model == 0xB7 || t.model == 0xBA || t.model == 0xBF ||
                               t.model == 0xAA || t.model == 0xAC || t.model == 0xC5 || t.model == 0xC6 || t.model == 0xBD);
    if (t.wsl) {
        t.pe_ok = false;
        t.pe_method = std::string("WSL: the guest's vCPUs are scheduled by Windows onto any logical processor, so which vCPU is a "
                                  "P-core (or a whole physical core) cannot be verified") +
                      (t.hybrid || hybrid_model ? " on this hybrid CPU" : "") +
                      "; the P-only arms are UNAVAILABLE (run from a native Linux boot for them)";
    } else if (!t.hybrid) {
        t.pe_ok = true;
        t.pe_method = "not a hybrid CPU (CPUID.7:EDX[15] clear): every core is a full-size core, counted as P";
    } else {
        bool all_typed = true, sys_agree = true, cap_agree = true, have_sys = false;
        for (const LCpu& l : t.cpus) have_sys = have_sys || l.sys != 0;
        long min_p = LONG_MAX, max_e = LONG_MIN;
        bool have_cap = true;
        for (const LCpu& l : t.cpus) {
            const char k = kind_of(l);
            if (k == '?') all_typed = false;
            if (have_sys && ((k == 'P' && l.sys != 1) || (k == 'E' && l.sys != 2))) sys_agree = false;
            if (l.cap < 0) have_cap = false;
            else if (k == 'P') min_p = std::min(min_p, l.cap);
            else if (k == 'E') max_e = std::max(max_e, l.cap);
        }
        if (have_cap && max_e != LONG_MIN && min_p != LONG_MAX) cap_agree = min_p > max_e;
        t.pe_ok = all_typed && (!have_sys || sys_agree);
        t.pe_method = std::string("hybrid CPU: CPUID leaf 0x1A core type read on every logical CPU (pinned)") +
                      (all_typed ? "" : " - SOME CPUs REPORT NO TYPE") +
                      (have_sys ? (sys_agree ? "; agrees with /sys/devices/cpu_core|cpu_atom/cpus" : "; DISAGREES with /sys/devices/cpu_core|cpu_atom/cpus")
                                : "; /sys/devices/cpu_core|cpu_atom absent") +
                      (have_cap && max_e != LONG_MIN ? (cap_agree ? "; cpu_capacity P > E" : "; cpu_capacity does not separate P from E (info)") : "");
    }
    // physical cores
    std::map<std::tuple<int, int, int>, PCore> m;
    for (const LCpu& l : t.cpus) {
        PCore& pc = m[{l.pkg, l.die, l.core}];
        pc.threads.push_back(l.cpu);
        const char k = kind_of(l);
        if (pc.threads.size() == 1) pc.kind = k;
        else if (pc.kind != k) pc.kind = '?';
    }
    for (auto& kv : m) {
        std::sort(kv.second.threads.begin(), kv.second.threads.end());
        t.cores.push_back(kv.second);
    }
    auto rankk = [](char k) { return k == 'P' ? 0 : k == 'E' ? 1 : 2; };
    std::stable_sort(t.cores.begin(), t.cores.end(), [&](const PCore& a, const PCore& b) {
        if (rankk(a.kind) != rankk(b.kind)) return rankk(a.kind) < rankk(b.kind);
        return a.threads[0] < b.threads[0];
    });
}

struct Cfg {
    std::string name, what;
    std::vector<int> cpus;      // cpus[0] = the host (submitting) thread, the rest = pool workers
    bool ok = false;
    std::string why;
};
std::vector<Cfg> make_configs(const Topo& t, const std::vector<std::string>& want) {
    std::vector<PCore> P, all = t.cores;
    for (const PCore& c : t.cores)
        if (c.kind == 'P') P.push_back(c);
    const bool pe = t.pe_ok;
    const std::string guest = t.wsl ? " [WSL guest topology, not verified]" : "";
    std::vector<Cfg> out;
    for (const std::string& w : want) {
        Cfg c;
        c.name = w;
        if (w == "P8") {
            c.what = "8 P-core threads (host + 7 pool workers), one per P-core";
            if (!pe) c.why = "P/E topology not verified (see the P/E line)";
            else if (P.size() < 8) c.why = "only " + std::to_string(P.size()) + " P-cores";
            else { for (int i = 0; i < 8; ++i) c.cpus.push_back(P[(size_t) i].threads[0]); c.ok = true; }
        } else if (w == "C20") {
            c.what = "20 physical-core threads (host + 19 pool workers), one per physical core" + guest;
            if (all.size() < 20) c.why = "this CPU has " + std::to_string(all.size()) + " physical cores";
            else { for (int i = 0; i < 20; ++i) c.cpus.push_back(all[(size_t) i].threads[0]); c.ok = true; }
        } else if (w == "P16s") {
            c.what = "16 P-core SMT threads (host + 15 pool workers): both hardware threads of 8 P-cores";
            int smt = 0;
            for (size_t i = 0; i < P.size() && i < 8; ++i) smt += P[i].threads.size() >= 2;
            if (!pe) c.why = "P/E topology not verified (see the P/E line)";
            else if (P.size() < 8 || smt < 8) c.why = "needs 8 P-cores with 2 hardware threads each";
            else {
                for (int i = 0; i < 8; ++i) c.cpus.push_back(P[(size_t) i].threads[0]);
                for (int i = 0; i < 8; ++i) c.cpus.push_back(P[(size_t) i].threads[1]);
                c.ok = true;
            }
        } else if (w == "L28") {
            c.what = "28 logical threads (host + 27 pool workers): every core's first thread, then second threads" + guest;
            std::vector<int> order;
            for (const PCore& pc : all) order.push_back(pc.threads[0]);
            for (const PCore& pc : all)
                for (size_t k = 1; k < pc.threads.size(); ++k) order.push_back(pc.threads[k]);
            if (order.size() < 28) c.why = "this machine has " + std::to_string(order.size()) + " logical CPUs";
            else { c.cpus.assign(order.begin(), order.begin() + 28); c.ok = true; }
        } else if (w.size() > 1 && w[0] == 'C' && w != "C20") {   // CALL = every physical core (fallback when C20 does not exist)
            c.what = std::to_string(all.size()) + " physical-core threads (host + " + std::to_string(all.size() - 1) +
                     " pool workers), every physical core (stand-in for C20 on this CPU)" + guest;
            c.name = "C" + std::to_string(all.size());
            for (const PCore& pc : all) c.cpus.push_back(pc.threads[0]);
            c.ok = all.size() >= 2;
            if (!c.ok) c.why = "fewer than 2 cores";
        } else {
            c.why = "unknown config name";
        }
        out.push_back(c);
    }
    return out;
}

// ---------------------------------------------------------------- fixture
struct FileRec { std::string name, sha; uint64_t size = 0, base = 0; };
struct LayerRec {
    int l = -1, gu = -1, dt = -1, fmt = -1, cached = 0, picked = 0;
    uint64_t blob = 0;
    double w = 0;
    std::string fname;
    cpu::NativeFmt nf;
};
struct ExpRec { int idx = 0, l = 0, e = 0, file = 0, rank = 0; uint64_t off = 0, bytes = 0; const uint8_t* ptr = nullptr; };
struct Fixture {
    std::vector<FileRec> files;
    std::vector<LayerRec> layers;
    std::vector<ExpRec> ex;
    std::vector<std::string> fmt_names;   // the distinct gate-up/down formats, in first-layer order
    std::vector<std::vector<int>> fmt_layers;
    std::vector<std::string> header;
    std::string manifest_sha;
    uint8_t* arena = nullptr;
    uint64_t arena_bytes = 0;
};
Fixture load_manifest(const std::string& dir) {
    Fixture fx;
    const std::string mpath = dir + "/fixture/manifest.tsv";
    std::ifstream f(mpath);
    if (!f) die("cannot read %s (run from the benchmark folder, or pass --dir)", mpath.c_str());
    fx.manifest_sha = sha256_file(mpath);
    std::string line;
    fx.layers.resize(48);
    while (std::getline(f, line)) {
        if (line.empty()) continue;
        if (line[0] == '#') { fx.header.push_back(line); continue; }
        const auto c = split(line, '\t');
        if (c[0] == "geometry") {
            if (std::atoi(c[1].c_str()) != H || std::atoi(c[2].c_str()) != FF) die("fixture geometry is not 2560 x 640");
        } else if (c[0] == "file") {
            FileRec r;
            r.name = c[1];
            r.size = std::strtoull(c[2].c_str(), nullptr, 10);
            r.sha = c[3];
            fx.files.push_back(r);
        } else if (c[0] == "layer") {
            LayerRec L;
            L.l = std::atoi(c[1].c_str());
            L.gu = std::atoi(c[2].c_str());
            L.dt = std::atoi(c[3].c_str());
            L.blob = std::strtoull(c[4].c_str(), nullptr, 10);
            L.w = std::atof(c[5].c_str());
            L.cached = std::atoi(c[6].c_str());
            L.picked = std::atoi(c[7].c_str());
            L.fname = c[8];
            std::string err;
            if (!cpu::native_fmt(L.gu, L.dt, H, FF, L.nf, err)) die("layer %d: %s", L.l, err.c_str());
            if (L.nf.bytes != L.blob) die("layer %d: blob %llu B but the formats make %zu", L.l, (unsigned long long) L.blob, L.nf.bytes);
            L.nf.layer = L.l;
            fx.layers[(size_t) L.l] = L;
        } else if (c[0] == "expert") {
            ExpRec e;
            e.idx = std::atoi(c[1].c_str());
            e.l = std::atoi(c[2].c_str());
            e.e = std::atoi(c[3].c_str());
            e.file = -1;
            for (size_t i = 0; i < fx.files.size(); ++i)
                if (fx.files[i].name == c[4]) e.file = (int) i;
            if (e.file < 0) die("expert %d: unknown file %s", e.idx, c[4].c_str());
            e.off = std::strtoull(c[5].c_str(), nullptr, 10);
            e.bytes = std::strtoull(c[6].c_str(), nullptr, 10);
            e.rank = std::atoi(c[7].c_str());
            fx.ex.push_back(e);
        }
    }
    for (LayerRec& L : fx.layers) {
        if (L.l < 0) die("manifest: a layer is missing");
        int fi = -1;
        for (size_t i = 0; i < fx.fmt_names.size(); ++i)
            if (fx.fmt_names[i] == L.fname) fi = (int) i;
        if (fi < 0) { fi = (int) fx.fmt_names.size(); fx.fmt_names.push_back(L.fname); fx.fmt_layers.emplace_back(); }
        L.fmt = fi;
        fx.fmt_layers[(size_t) fi].push_back(L.l);
    }
    uint64_t base = 0;
    for (FileRec& r : fx.files) { r.base = base; base += r.size; }
    fx.arena_bytes = base;
    for (const ExpRec& e : fx.ex)
        if (e.bytes != fx.layers[(size_t) e.l].blob || e.off + e.bytes > fx.files[(size_t) e.file].size)
            die("expert %d: size or offset does not fit", e.idx);
    return fx;
}

std::string g_load_note, g_mlock_note, g_thp_note;
void load_arena(Fixture& fx, const std::string& dir, bool thp, bool verify) {
    const uint64_t align = 2ull << 20;
    const uint64_t bytes = (fx.arena_bytes + align - 1) / align * align;
    void* p = mmap(nullptr, bytes + align, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (p == MAP_FAILED) die("cannot map %llu bytes for the experts", (unsigned long long) bytes);
    uint8_t* a = (uint8_t*) (((uintptr_t) p + align - 1) & ~(uintptr_t) (align - 1));
    madvise(a, bytes, thp ? MADV_HUGEPAGE : MADV_NOHUGEPAGE);
    fx.arena = a;
    std::vector<std::string> got(fx.files.size());
    std::vector<std::string> errs(fx.files.size());
    const double t0 = now_us();
    std::vector<std::thread> th;
    for (size_t i = 0; i < fx.files.size(); ++i)
        th.emplace_back([&, i] {
            const FileRec& r = fx.files[i];
            const std::string path = dir + "/fixture/" + r.name;
            const int fd = open(path.c_str(), O_RDONLY);
            if (fd < 0) { errs[i] = "cannot open " + path; return; }
            Sha256 s;
            uint64_t at = 0;
            while (at < r.size) {
                const size_t want = (size_t) std::min<uint64_t>(16u << 20, r.size - at);
                const ssize_t n = pread(fd, a + r.base + at, want, (off_t) at);
                if (n <= 0) { errs[i] = "short read in " + path; break; }
                if (verify) s.update(a + r.base + at, (size_t) n);
                at += (uint64_t) n;
            }
            posix_fadvise(fd, 0, 0, POSIX_FADV_DONTNEED);   // the copy is in the arena now; give the page cache back
            close(fd);
            if (verify) got[i] = s.hex();
        });
    for (auto& x : th) x.join();
    for (size_t i = 0; i < fx.files.size(); ++i) {
        if (!errs[i].empty()) die("%s", errs[i].c_str());
        if (verify && got[i] != fx.files[i].sha) die("fixture file %s: sha256 %s, manifest says %s (a bad copy?)",
                                                     fx.files[i].name.c_str(), got[i].c_str(), fx.files[i].sha.c_str());
    }
    const double t1 = now_us();
    for (ExpRec& e : fx.ex) e.ptr = a + fx.files[(size_t) e.file].base + e.off;
    // prefault: every page was written by the read above; touch once more so residency is explicit
    volatile uint64_t sink = 0;
    for (uint64_t o = 0; o < fx.arena_bytes; o += 4096) sink += a[o];
    (void) sink;
    char buf[256];
    std::snprintf(buf, sizeof buf, "%.2f GiB read in %.1f s%s, page cache dropped after each file", fx.arena_bytes / 1073741824.0,
                  (t1 - t0) / 1e6, verify ? " with sha256 checked against the manifest (all match)" : " (sha256 NOT checked: --no-verify)");
    g_load_note = buf;
    if (mlock(a, fx.arena_bytes) == 0) g_mlock_note = "mlock: the expert arena is locked in RAM";
    else {
        struct rlimit rl;
        getrlimit(RLIMIT_MEMLOCK, &rl);
        std::snprintf(buf, sizeof buf, "mlock: not possible (%s; RLIMIT_MEMLOCK %llu KiB) - pages may be swapped; the timed region is checked",
                      std::strerror(errno), (unsigned long long) (rl.rlim_cur == RLIM_INFINITY ? 0 : rl.rlim_cur / 1024));
        g_mlock_note = buf;
    }
    std::snprintf(buf, sizeof buf, "THP for the arena: %s (system setting: %s); AnonHugePages of this process %ld KiB",
                  thp ? "MADV_HUGEPAGE (--thp on)" : "MADV_NOHUGEPAGE (default: 4 KiB pages, as the engine's pinned arena)",
                  slurp("/sys/kernel/mm/transparent_hugepage/enabled").c_str(), smaps_kb("AnonHugePages"));
    g_thp_note = buf;
}
// only the experts the preflight needs (no full load)
void load_some(Fixture& fx, const std::string& dir, const std::vector<int>& which) {
    uint64_t total = 0;
    for (int i : which) total += (fx.ex[(size_t) i].bytes + 4095) / 4096 * 4096;
    uint8_t* a = (uint8_t*) aligned_alloc(4096, total);
    uint64_t at = 0;
    for (int i : which) {
        ExpRec& e = fx.ex[(size_t) i];
        const std::string path = dir + "/fixture/" + fx.files[(size_t) e.file].name;
        const int fd = open(path.c_str(), O_RDONLY);
        if (fd < 0) die("cannot open %s", path.c_str());
        if (pread(fd, a + at, e.bytes, (off_t) e.off) != (ssize_t) e.bytes) die("short read %s", path.c_str());
        posix_fadvise(fd, (off_t) e.off, (off_t) e.bytes, POSIX_FADV_DONTNEED);
        close(fd);
        e.ptr = a + at;
        at += (e.bytes + 4095) / 4096 * 4096;
    }
}
long arena_nonresident(const Fixture& fx) {
    if (fx.arena == nullptr) return -1;
    const size_t pages = (fx.arena_bytes + 4095) / 4096;
    std::vector<unsigned char> v(pages);
    if (mincore(fx.arena, fx.arena_bytes, v.data()) != 0) return -1;
    long n = 0;
    for (unsigned char c : v) n += (c & 1) == 0;
    return n;
}

// ---------------------------------------------------------------- activations (the job input: Q8_K rows)
struct ActPool {
    std::vector<std::vector<float>> x;              // float rows (references only)
    std::vector<std::vector<uint8_t>> q;            // the quantized rows the engine would send (kNativeActBytes each)
};
ActPool make_acts(const cpu::NativeFmt& f, int n, uint64_t seed) {
    ActPool p;
    std::mt19937_64 rng(seed);
    std::normal_distribution<float> nd(0.f, 1.f);
    std::uniform_real_distribution<float> ud(0.f, 1.f);
    for (int t = 0; t < n; ++t) {
        std::vector<float> x(H);
        for (int i = 0; i < H; ++i) {
            float v = nd(rng);
            if (ud(rng) < 0.01f) v *= 8.f;   // a few outlier channels, as normed hidden states have
            x[(size_t) i] = v;
        }
        std::vector<uint8_t> q(cpu::kNativeActBytes);
        cpu::native_quant_act(f, x.data(), q.data());
        p.x.push_back(std::move(x));
        p.q.push_back(std::move(q));
    }
    return p;
}

// ---------------------------------------------------------------- what the engine's dispatch runs (same predicates)
std::string kernel_gu(const cpu::NativeFmt& f, int nt) {
    const char* tn = ggml_type_name((ggml_type) f.gu_type);
    if (cpu::cpu_avx512_ok()) return "AVX-512 (unexpected)";
    if (nt >= cpu::native_gu_mt_min(f.gu_type) && cpu::cpu_avx2_ok() && cpu::iq256_supported(f.gu_type))
        return std::string("Strata iq256_gu_rows (AVX2 multi-token rows)");
    return std::string("ggml-cpu vec_dot ") + tn + " x q8_K (AVX2 build), per row and token";
}
std::string kernel_down(const cpu::NativeFmt& f, int nt) {
    if (cpu::q2_native_kernels(f.d_type)) return "Strata q2_0_gguf_rows_multi_avx2 (any token count)";
    if (f.d_type == 20 && nt >= 2 && cpu::cpu_avx2_ok()) return "Strata iq4nl256_down_rows (AVX2 multi-token)";
    return std::string("ggml-cpu vec_dot ") + ggml_type_name((ggml_type) f.d_type) + " x " + ggml_type_name((ggml_type) f.d_act) +
           " (AVX2 build), per row and token";
}
std::string kernel_hq(const cpu::NativeFmt& f) {
    if (cpu::q2_native_kernels(f.d_type)) return "Strata act_quant_q8_1_avx2 (int8, fp32 scale per 32)";
    if (f.d_act == (int) GGML_TYPE_Q8_K) return "Strata q8k_quant_avx2 (= ggml's q8_K bytes)";
    return std::string("ggml-cpu from_float -> ") + ggml_type_name((ggml_type) f.d_act);
}
std::string variant_str(int v) {
    std::string s = (v & cpu::kIq256Gather) ? "gathered grid lookups" : "scalar grid lookups";
    s += (v & cpu::kIq256Vnni) ? " + AVX-VNNI (VEX) dot copies" : ", no AVX-VNNI copies";
    return s;
}
int variant_on(int c) {
    int v = -1;
    std::thread th([&] { if (pin_self(c)) v = cpu::iq256_variant(); });
    th.join();
    return v;
}

// ---------------------------------------------------------------- correctness preflight
double rel_l2(const float* a, const double* ref, int n) {
    double e = 0, r = 0;
    for (int i = 0; i < n; ++i) { const double d = (double) a[i] - ref[i]; e += d * d; r += ref[i] * ref[i]; }
    return r > 0 ? std::sqrt(e / r) : std::sqrt(e);
}
std::vector<float> deq_rows(int type, const uint8_t* w, size_t row_bytes, int rows, int n) {
    std::vector<float> out((size_t) rows * n);
    const auto* tr = ggml_get_type_traits((ggml_type) type);
    if (tr == nullptr || tr->to_float == nullptr) die("no reference dequantizer for type %d", type);
    for (int r = 0; r < rows; ++r) tr->to_float(w + (size_t) r * row_bytes, out.data() + (size_t) r * n, n);
    return out;
}
std::vector<double> deq_q8k(const uint8_t* q, int n) {   // block_q8_K: float d; int8 qs[256]; int16 bsums[16] (292 B)
    std::vector<double> x((size_t) n);
    for (int b = 0; b < n / 256; ++b) {
        const uint8_t* blk = q + (size_t) b * 292;
        float d;
        std::memcpy(&d, blk, 4);
        for (int i = 0; i < 256; ++i) x[(size_t) b * 256 + i] = (double) d * (double) (int8_t) blk[4 + i];
    }
    return x;
}
struct Check {
    std::string fmt;
    int layer = 0, e0 = 0, e1 = 0;
    double s1[2] = {0, 0}, s2[2] = {0, 0}, e2e[2] = {0, 0}, nt12 = 0;
    bool pool_bitwise[2] = {false, false};
    double pool_maxdiff[2] = {0, 0};
    bool pass = false;
};
// the engine's stage calls for one expert (exactly what the pool's drain calls for a native layer)
void engine_expert(const cpu::NativeFmt& f, const uint8_t* blob, const void* const* act, int nt, float (*ff)[FF],
                   float (*out)[H], std::vector<double>* hdeq) {
    float* ffp[cpu::MAXT];
    float* op[cpu::MAXT];
    for (int t = 0; t < nt; ++t) { ffp[t] = ff[t]; op[t] = out[t]; }
    cpu::native_gu_rows(f, blob, act, nt, ffp, 0, FF);
    if (cpu::q2_native_kernels(f.d_type)) {
        static thread_local cpu::ActQ a2[cpu::MAXT];
        const cpu::ActQ* ap[cpu::MAXT];
        for (int t = 0; t < nt; ++t) {
            cpu::act_quant_any(ff[t], FF, a2[t]);
            ap[t] = &a2[t];
            if (hdeq) {
                hdeq[t].assign(FF, 0.0);
                for (int i = 0; i < FF; ++i) hdeq[t][(size_t) i] = (double) a2[t].q[i] * (double) a2[t].scale[i / 32];
            }
        }
        cpu::q2_rows_any(blob + f.down_off, f.d_row, (int) (f.n_ff / 64), ap, nt, op, 0, H);
    } else {
        static thread_local std::vector<uint8_t> hq[cpu::MAXT];
        const void* hp[cpu::MAXT];
        for (int t = 0; t < nt; ++t) {
            hq[t].assign(cpu::kNativeHBytes, 0);
            cpu::native_quant_h(f, ff[t], hq[t].data());
            hp[t] = hq[t].data();
            if (hdeq) {
                std::vector<float> h(FF);
                ggml_get_type_traits((ggml_type) f.d_act)->to_float(hq[t].data(), h.data(), FF);
                hdeq[t].assign(h.begin(), h.end());
            }
        }
        cpu::native_down_rows(f, blob, hp, nt, op, 0, H);
    }
}
std::vector<Check> preflight(const Fixture& fx, const std::vector<int>& probe, const std::vector<ActPool>& acts) {
    std::vector<Check> res;
    cpu::set_pool_cores({});
    const int nlog = (int) std::thread::hardware_concurrency();
    cpu::ExpertPool pool(std::max(1, std::min(3, nlog - 1)), false, true);
    for (size_t fi = 0; fi < fx.fmt_names.size(); ++fi) {
        const int i0 = probe[3 * fi], i1 = probe[3 * fi + 1];
        const ExpRec& E0 = fx.ex[(size_t) i0];
        const ExpRec& E1 = fx.ex[(size_t) i1];
        const LayerRec& L = fx.layers[(size_t) E0.l];
        const cpu::NativeFmt& f = L.nf;
        Check c;
        c.fmt = fx.fmt_names[fi];
        c.layer = L.l;
        c.e0 = E0.e;
        c.e1 = E1.e;
        const ActPool& ap = acts[fi];
        const void* act[2] = {ap.q[0].data(), ap.q[1].data()};
        // reference: weights dequantized by ggml-base's to_float, the same Q8_K input dequantized, float64 sums
        const std::vector<float> wg = deq_rows(f.gu_type, E0.ptr, f.gu_row, FF, H);
        const std::vector<float> wu = deq_rows(f.gu_type, E0.ptr + f.up_off, f.gu_row, FF, H);
        const std::vector<float> wd = deq_rows(f.d_type, E0.ptr + f.down_off, f.d_row, H, FF);
        std::vector<double> ffref[2];
        for (int t = 0; t < 2; ++t) {
            const std::vector<double> x = deq_q8k(ap.q[(size_t) t].data(), H);
            ffref[t].assign(FF, 0.0);
            for (int r = 0; r < FF; ++r) {
                double g = 0, u = 0;
                const float* gr = wg.data() + (size_t) r * H;
                const float* ur = wu.data() + (size_t) r * H;
                for (int i = 0; i < H; ++i) { g += (double) gr[i] * x[(size_t) i]; u += (double) ur[i] * x[(size_t) i]; }
                ffref[t][(size_t) r] = g / (1.0 + std::exp(-g)) * u;
            }
        }
        auto down_ref = [&](const std::vector<double>& h) {
            std::vector<double> o(H, 0.0);
            for (int j = 0; j < H; ++j) {
                const float* dr = wd.data() + (size_t) j * FF;
                double s = 0;
                for (int r = 0; r < FF; ++r) s += (double) dr[r] * h[(size_t) r];
                o[(size_t) j] = s;
            }
            return o;
        };
        const std::vector<double> e2eref[2] = {down_ref(ffref[0]), down_ref(ffref[1])};
        static float ff[2][FF], out[2][H], ff1[2][FF], out1[2][H];
        std::vector<double> hd[2];
        bool ok = true;
        for (int nt = 1; nt <= 2; ++nt) {
            engine_expert(f, E0.ptr, act, nt, ff, out, hd);
            double s1 = 0, s2 = 0, e2 = 0;
            for (int t = 0; t < nt; ++t) {
                s1 = std::max(s1, rel_l2(ff[t], ffref[t].data(), FF));
                const std::vector<double> o2 = down_ref(hd[t]);
                s2 = std::max(s2, rel_l2(out[t], o2.data(), H));
                e2 = std::max(e2, rel_l2(out[t], e2eref[t].data(), H));
            }
            c.s1[nt - 1] = s1;
            c.s2[nt - 1] = s2;
            c.e2e[nt - 1] = e2;
            ok = ok && s1 <= kStageTol && s2 <= kStageTol && e2 <= kE2eTol;
            if (nt == 1) { std::memcpy(ff1, ff, sizeof ff); std::memcpy(out1, out, sizeof out); }
        }
        {   // the one-token path (ggml dot) against the multi-token path for token 0: different summation order (#152)
            double m = 0, r = 0;
            for (int j = 0; j < H; ++j) { m = std::max(m, (double) std::fabs(out1[0][j] - out[0][j])); r = std::max(r, (double) std::fabs(out[0][j])); }
            c.nt12 = r > 0 ? m / r : m;
        }
        // the pool (two experts, as a job): bitwise the direct stage calls?
        for (int nt = 1; nt <= 2; ++nt) {
            static float want[2][2][H], got[2][2][H];
            static float wff[2][FF];
            const uint8_t* blobs[2] = {E0.ptr, E1.ptr};
            for (int e = 0; e < 2; ++e) {
                float (*wo)[H] = want[e];
                engine_expert(f, blobs[e], act, nt, wff, wo, nullptr);
            }
            cpu::ExpertJobMulti jobs[2];
            for (int e = 0; e < 2; ++e) {
                jobs[e].blob = blobs[e];
                jobs[e].nt = nt;
                jobs[e].fmt = nullptr;
                for (int t = 0; t < nt; ++t) { jobs[e].nact[t] = act[t]; jobs[e].act[t] = nullptr; jobs[e].out[t] = got[e][t]; }
            }
            pool.run_split_multi_native(f, jobs, 2, cpu::NativeArithmetic::Default);
            bool bw = true;
            double md = 0;
            for (int e = 0; e < 2; ++e)
                for (int t = 0; t < nt; ++t) {
                    if (std::memcmp(want[e][t], got[e][t], sizeof(float) * H) != 0) bw = false;
                    for (int j = 0; j < H; ++j) md = std::max(md, (double) std::fabs(want[e][t][j] - got[e][t][j]));
                }
            c.pool_bitwise[nt - 1] = bw;
            c.pool_maxdiff[nt - 1] = md;
            ok = ok && bw;
        }
        c.pass = ok;
        res.push_back(c);
    }
    return res;
}

// ---------------------------------------------------------------- job plan
struct JobType { int k, nt; const char* name; };
const JobType kTypes[6] = {{1, 1, "1 expert x 1 row"}, {1, 2, "1 expert x 2 rows"}, {2, 1, "2 experts x 1 row"},
                           {2, 2, "2 experts x 2 rows"}, {3, 1, "3 experts x 1 row"}, {3, 2, "3 experts x 2 rows"}};
struct Job { int jt = 0, fmt = 0, layer = 0, k = 0, nt = 0, a0 = 0; int ex[3] = {0, 0, 0}; uint64_t bytes = 0; };
struct Plan { std::vector<Job> warm, timed; long reuse_imm = 0; double reuse_min_mib = 0, reuse_p1_mib = 0; };
Plan make_plan(const Fixture& fx, int samples, int warm, uint64_t seed) {
    std::mt19937_64 rng(seed);
    const int nf = (int) fx.fmt_names.size();
    std::vector<std::vector<int>> fcyc((size_t) nf), lcyc(48);
    for (const ExpRec& e : fx.ex) {
        fcyc[(size_t) fx.layers[(size_t) e.l].fmt].push_back(e.idx);
        lcyc[(size_t) e.l].push_back(e.idx);
    }
    for (auto& v : fcyc) std::shuffle(v.begin(), v.end(), rng);
    for (auto& v : lcyc) std::shuffle(v.begin(), v.end(), rng);
    std::vector<size_t> fc((size_t) nf, 0), lc(48, 0);
    std::vector<std::pair<int, int>> sched;
    for (int jt = 0; jt < 6; ++jt)
        for (int f = 0; f < nf; ++f)
            for (int s = 0; s < samples; ++s) sched.push_back({jt, f});
    std::shuffle(sched.begin(), sched.end(), rng);
    std::vector<std::pair<int, int>> wsched;
    std::uniform_int_distribution<int> djt(0, 5), dff(0, nf - 1);
    for (int i = 0; i < warm; ++i) wsched.push_back({djt(rng), dff(rng)});
    int arow = 0;
    auto build = [&](const std::pair<int, int>& s) {
        Job j;
        j.jt = s.first;
        j.fmt = s.second;
        j.k = kTypes[j.jt].k;
        j.nt = kTypes[j.jt].nt;
        const auto& fv = fcyc[(size_t) j.fmt];
        j.layer = fx.ex[(size_t) fv[fc[(size_t) j.fmt]++ % fv.size()]].l;   // the layer, in proportion to its experts
        const auto& lv = lcyc[(size_t) j.layer];
        for (int q = 0; q < j.k; ++q) j.ex[q] = lv[lc[(size_t) j.layer]++ % lv.size()];
        j.bytes = (uint64_t) j.k * fx.layers[(size_t) j.layer].blob;
        j.a0 = arow;
        arow = (arow + j.nt) % 62;
        return j;
    };
    Plan p;
    for (auto& s : wsched) p.warm.push_back(build(s));
    for (auto& s : sched) p.timed.push_back(build(s));
    // reuse distances over warm-up + timed sequence: bytes of other experts read since an expert's previous use
    std::vector<double> last((size_t) fx.ex.size(), -1);
    double streamed = 0;
    std::vector<double> d;
    long imm = 0;
    std::vector<int> prev;
    auto scan = [&](const Job& j) {
        for (int q = 0; q < j.k; ++q) {
            const int e = j.ex[q];
            if (last[(size_t) e] >= 0) d.push_back((streamed - last[(size_t) e]) / 1048576.0);
            if (std::find(prev.begin(), prev.end(), e) != prev.end()) ++imm;
        }
        for (int q = 0; q < j.k; ++q) { streamed += (double) fx.ex[(size_t) j.ex[q]].bytes; last[(size_t) j.ex[q]] = streamed; }
        prev.assign(j.ex, j.ex + j.k);
    };
    for (auto& j : p.warm) scan(j);
    for (auto& j : p.timed) scan(j);
    std::sort(d.begin(), d.end());
    p.reuse_imm = imm;
    p.reuse_min_mib = d.empty() ? 0 : d.front();
    p.reuse_p1_mib = d.empty() ? 0 : d[d.size() / 100];
    return p;
}

// ---------------------------------------------------------------- statistics
double quantile(std::vector<double> v, double q) {
    if (v.empty()) return NAN;
    std::sort(v.begin(), v.end());
    const double pos = q * (double) (v.size() - 1);
    const size_t i = (size_t) pos;
    const double fr = pos - (double) i;
    return i + 1 < v.size() ? v[i] * (1 - fr) + v[i + 1] * fr : v[i];
}
double wquantile(std::vector<std::pair<double, double>> v, double q) {   // (value, weight)
    if (v.empty()) return NAN;
    std::sort(v.begin(), v.end());
    double tot = 0;
    for (auto& x : v) tot += x.second;
    double c = 0;
    for (auto& x : v) {
        c += x.second;
        if (c >= q * tot) return x.first;
    }
    return v.back().first;
}

struct RunResult {
    std::string cfg;
    std::vector<double> lat;    // per timed job, us
};

// one job through the engine's pool: the same code for the timed loop and the self-test
struct JobRunner {
    const Fixture& fx;
    const std::vector<ActPool>& acts;
    float out[3][2][H];
    cpu::ExpertJobMulti js[3];
    JobRunner(const Fixture& f, const std::vector<ActPool>& a) : fx(f), acts(a) {}
    double run(cpu::ExpertPool& pool, const Job& j) {
        const LayerRec& L = fx.layers[(size_t) j.layer];
        const ActPool& ap = acts[(size_t) L.fmt];
        for (int q = 0; q < j.k; ++q) {
            js[q] = cpu::ExpertJobMulti{};
            js[q].blob = fx.ex[(size_t) j.ex[q]].ptr;
            js[q].nt = j.nt;
            js[q].fmt = nullptr;
            for (int t = 0; t < j.nt; ++t) {
                js[q].nact[t] = ap.q[(size_t) (j.a0 + t)].data();
                js[q].act[t] = nullptr;
                js[q].out[t] = out[q][t];
            }
        }
        const double t0 = now_us();
        pool.run_split_multi_native(L.nf, js, j.k, cpu::NativeArithmetic::Default);
        return now_us() - t0;
    }
};

// ---------------------------------------------------------------- one CPU config
RunResult run_config(const Fixture& fx, const Topo& topo, const Cfg& c, const Plan& plan, const std::vector<ActPool>& acts,
                     double gap_us, long mem_floor_kb) {
    RunResult rr;
    rr.cfg = c.name;
    const long ma = meminfo_kb("MemAvailable");
    if (ma >= 0 && ma < mem_floor_kb) die("MemAvailable %ld MiB is under the floor (%ld MiB) before %s", ma / 1024, mem_floor_kb / 1024, c.name.c_str());
    outf("\n=== config %s: %s\n", c.name.c_str(), c.what.c_str());
    std::vector<int> workers(c.cpus.begin() + 1, c.cpus.end());
    set_self_mask(topo.allowed);   // the pool reads the caller's allowed CPUs while it is built
    cpu::set_pool_cores(workers);
    cpu::ExpertPool pool((int) workers.size(), true, true, cpu::PoolAffinity::All, 0);
    if (!pin_self(c.cpus[0])) die("cannot pin the host thread to CPU %d", c.cpus[0]);
    if (pool.workers() != (int) workers.size() || pool.worker_cores() != workers)
        outf("WARNING: the pool did not take the worker list as given: %d workers on CPUs %s\n", pool.workers(),
             cpulist(pool.worker_cores()).c_str());
    auto kind = [&](int cpu_id) {
        for (const PCore& pc : topo.cores)
            if (std::find(pc.threads.begin(), pc.threads.end(), cpu_id) != pc.threads.end()) return pc.kind;
        return '?';
    };
    int np = 0, ne = 0, nu = 0;
    for (int x : c.cpus) { const char k = kind(x); np += k == 'P'; ne += k == 'E'; nu += k == '?'; }
    outf("layout: host thread on CPU %d (mask %s), %d pool workers on CPUs %s (mask %s; pool: %d workers, host works too = %s)\n",
         c.cpus[0], maskhex({c.cpus[0]}).c_str(), (int) workers.size(), cpulist(workers).c_str(), maskhex(workers).c_str(), pool.workers(),
         pool.host_works() ? "yes" : "no");
    outf("        %s\n", pool.placement_line().c_str());
    outf("        threads by core type: %d on P-cores, %d on E-cores, %d unknown%s\n", np, ne, nu,
         topo.hybrid ? "" : " (not a hybrid CPU: P = every core)");
    std::set<char> kinds;
    for (int x : c.cpus) kinds.insert(kind(x));
    for (char k : kinds) {
        int sample = -1;
        for (int x : c.cpus) if (kind(x) == k) { sample = x; break; }
        outf("        AVX2 i-quant row variant on a %c-core thread (CPU %d): %s\n", k, sample, variant_str(variant_on(sample)).c_str());
    }
    std::unique_ptr<JobRunner> runner(new JobRunner(fx, acts));
    auto run_job = [&](const Job& j) { return runner->run(pool, j); };
    auto spin_until = [](double t) { while (now_us() < t) _mm_pause(); };
    // warm-up (not timed): caches, TLB, clocks, first-use initialisation of every format and job type
    double next = now_us();
    const double w0 = now_us();
    for (const Job& j : plan.warm) {
        spin_until(next);
        (void) run_job(j);
        next = now_us() + gap_us;
    }
    const double w1 = now_us();
    // timed region
    const long nr0 = arena_nonresident(fx);
    struct rusage u0, u1;
    getrusage(RUSAGE_SELF, &u0);
    const long si0 = vmstat("pswpin"), so0 = vmstat("pswpout"), vs0 = status_kb("VmSwap");
    const std::string la0 = slurp("/proc/loadavg");
    const CpuTimes ct0 = proc_stat();
    const unsigned long long st0 = self_ticks();
    rr.lat.resize(plan.timed.size());
    const double t0 = now_us();
    next = now_us();
    for (size_t i = 0; i < plan.timed.size(); ++i) {
        spin_until(next);
        rr.lat[i] = run_job(plan.timed[i]);
        next = now_us() + gap_us;
    }
    const double t1 = now_us();
    getrusage(RUSAGE_SELF, &u1);
    const long si1 = vmstat("pswpin"), so1 = vmstat("pswpout"), vs1 = status_kb("VmSwap");
    const CpuTimes ct1 = proc_stat();
    const unsigned long long st1 = self_ticks();
    const long nr1 = arena_nonresident(fx);
    const long hz = sysconf(_SC_CLK_TCK);
    const double other = ((double) (ct1.busy - ct0.busy) - (double) (st1 - st0)) / (double) hz;
    const double wall = (t1 - t0) / 1e6;
    outf("warm-up: %zu jobs in %.1f s (not timed); timed: %zu jobs in %.1f s, %.0f us idle gap between jobs (host spins, workers parked)\n",
         plan.warm.size(), (w1 - w0) / 1e6, plan.timed.size(), wall, gap_us);
    const long minflt = u1.ru_minflt - u0.ru_minflt, majflt = u1.ru_majflt - u0.ru_majflt;
    outf("timed region: page faults minor %ld, major %ld; swap-ins %ld, swap-outs %ld pages (system-wide); VmSwap %ld -> %ld KiB;\n"
         "              expert pages not resident (mincore) before %ld, after %ld; context switches voluntary %ld, involuntary %ld\n",
         minflt, majflt, si1 - si0, so1 - so0, vs0, vs1, nr0, nr1, u1.ru_nvcsw - u0.ru_nvcsw, u1.ru_nivcsw - u0.ru_nivcsw);
    outf("              other processes' CPU time during it: %.2f CPU-s over %.1f s (%.2f cores on average); load average before: %s\n",
         std::max(0.0, other), wall, std::max(0.0, other) / std::max(wall, 1e-9), la0.c_str());
    const bool clean = majflt == 0 && (si1 - si0) == 0 && (so1 - so0) == 0 && vs1 <= 0 && nr1 == 0;
    outf("              %s%s\n", clean ? "CLEAN: no major fault, no swap traffic, every expert page resident"
                                       : "NOT CLEAN: faults, swap traffic or non-resident pages inside the timed region - treat this config's numbers with care",
         minflt > 0 ? " (minor faults are page-table work without I/O)" : "");
    set_self_mask(topo.allowed);
    return rr;
}

// ---------------------------------------------------------------- reports
// the latencies of one job type, per format and mixed over the formats with weights w (a format's share of the workload;
// each of its samples carries w / n)
struct WStat { double p50 = NAN, p90 = NAN, p99 = NAN, bytes = 0, bw_med = NAN; };
WStat wstat(const Fixture& fx, const Plan& plan, const std::vector<double>& lat, int jt, const std::vector<double>& w) {
    std::vector<std::pair<double, double>> wl, wbw;
    WStat r;
    for (size_t f = 0; f < fx.fmt_names.size(); ++f) {
        size_t n = 0;
        double bytes = 0;
        for (size_t i = 0; i < plan.timed.size(); ++i)
            if (plan.timed[i].jt == jt && plan.timed[i].fmt == (int) f) { ++n; bytes += (double) plan.timed[i].bytes; }
        if (n == 0) continue;
        for (size_t i = 0; i < plan.timed.size(); ++i)
            if (plan.timed[i].jt == jt && plan.timed[i].fmt == (int) f) {
                wl.push_back({lat[i], w[f] / (double) n});
                wbw.push_back({(double) plan.timed[i].bytes / (lat[i] * 1e3), w[f] / (double) n});
            }
        r.bytes += w[f] * bytes / (double) n;
    }
    r.p50 = wquantile(wl, 0.5);
    r.p90 = wquantile(wl, 0.9);
    r.p99 = wquantile(wl, 0.99);
    r.bw_med = wquantile(wbw, 0.5);
    return r;
}
void report_config(const Fixture& fx, const Plan& plan, const RunResult& r, const std::vector<double>& wf, const std::vector<double>& wu) {
    outf("\nlatency per job type and format [%s] (us; effective bandwidth = unique expert weight bytes / latency, at p50):\n", r.cfg.c_str());
    outf("  %-20s %-16s %6s %8s %8s %8s %8s %8s %9s\n", "job type", "format", "n", "p50", "p90", "p99", "max", "mean", "GB/s@p50");
    for (int jt = 0; jt < 6; ++jt) {
        for (size_t f = 0; f < fx.fmt_names.size(); ++f) {
            std::vector<double> v;
            double bytes = 0;
            for (size_t i = 0; i < plan.timed.size(); ++i)
                if (plan.timed[i].jt == jt && plan.timed[i].fmt == (int) f) { v.push_back(r.lat[i]); bytes += (double) plan.timed[i].bytes; }
            if (v.empty()) continue;
            bytes /= (double) v.size();
            double mean = 0;
            for (double x : v) mean += x;
            mean /= (double) v.size();
            const double p50 = quantile(v, 0.5);
            outf("  %-20s %-16s %6zu %8.1f %8.1f %8.1f %8.1f %8.1f %9.1f\n", kTypes[jt].name, fx.fmt_names[f].c_str(), v.size(), p50,
                 quantile(v, 0.9), quantile(v, 0.99), *std::max_element(v.begin(), v.end()), mean, bytes / (p50 * 1e3));
        }
        const WStat a = wstat(fx, plan, r.lat, jt, wf), b = wstat(fx, plan, r.lat, jt, wu);
        outf("  %-20s %-16s %6s %8.1f %8.1f %8.1f %8s %8s %9.1f   (median of per-job bandwidth %.1f GB/s)\n", kTypes[jt].name,
             "WEIGHTED", "", a.p50, a.p90, a.p99, "", "", a.bytes / (a.p50 * 1e3), a.bw_med);
        outf("  %-20s %-16s %6s %8.1f %8.1f %8.1f %8s %8s %9.1f\n", kTypes[jt].name, "per-layer equal", "", b.p50, b.p90, b.p99, "", "",
             b.bytes / (b.p50 * 1e3));
    }
}
void report_summary(const Fixture& fx, const Plan& plan, const std::vector<std::pair<Cfg, RunResult>>& runs, const std::vector<double>& wf) {
    outf("\n--- summary (WEIGHTED = the CPU-served workload mix; p50 / p99 in us; GB/s = effective expert bandwidth at p50)\n");
    outf("  %-5s", "cfg");
    for (int jt = 0; jt < 6; ++jt) outf(" | %-22s", kTypes[jt].name);
    outf("\n");
    for (auto& pr : runs) {
        outf("  %-5s", pr.first.name.c_str());
        for (int jt = 0; jt < 6; ++jt) {
            const WStat a = wstat(fx, plan, pr.second.lat, jt, wf);
            char b[64];
            std::snprintf(b, sizeof b, "%.1f/%.1f %.1fGB/s", a.p50, a.p99, a.bytes / (a.p50 * 1e3));
            outf(" | %-22s", b);
        }
        outf("\n");
    }
    outf("\nPASS LINES (X14: median single-expert job <= ~%.0f us, about 20 GB/s; p99 reported separately, not part of the pass):\n", kPassUs);
    for (auto& pr : runs) {
        const WStat a = wstat(fx, plan, pr.second.lat, 0, wf), b = wstat(fx, plan, pr.second.lat, 1, wf);
        outf("  %-5s %s: weighted median single-expert job (1 row) %.1f us %s 102 us (effective %.1f GB/s); p99 %.1f us\n",
             pr.first.name.c_str(), a.p50 <= kPassUs ? "PASS" : "FAIL", a.p50, a.p50 <= kPassUs ? "<=" : ">", a.bytes / (a.p50 * 1e3), a.p99);
        outf("  %-5s info: single-expert job with 2 rows: median %.1f us (effective %.1f GB/s); p99 %.1f us\n", pr.first.name.c_str(),
             b.p50, b.bytes / (b.p50 * 1e3), b.p99);
    }
    outf("A pass means \"worth a separate network experiment\", nothing more; this is not a decode-speed prediction.\n");
    outf("\n--- tsv (cfg, job type, format, n, p50_us, p99_us, mean_us, bytes per job)\n");
    for (auto& pr : runs)
        for (int jt = 0; jt < 6; ++jt) {
            for (size_t f = 0; f < fx.fmt_names.size(); ++f) {
                std::vector<double> v;
                double bytes = 0;
                for (size_t i = 0; i < plan.timed.size(); ++i)
                    if (plan.timed[i].jt == jt && plan.timed[i].fmt == (int) f) { v.push_back(pr.second.lat[i]); bytes = (double) plan.timed[i].bytes; }
                double mean = 0;
                for (double x : v) mean += x;
                outf("tsv\t%s\tE%dT%d\t%s\t%zu\t%.2f\t%.2f\t%.2f\t%.0f\n", pr.first.name.c_str(), kTypes[jt].k, kTypes[jt].nt,
                     fx.fmt_names[f].c_str(), v.size(), quantile(v, 0.5), quantile(v, 0.99), mean / (double) std::max<size_t>(1, v.size()), bytes);
            }
            const WStat a = wstat(fx, plan, pr.second.lat, jt, wf);
            outf("tsv\t%s\tE%dT%d\tWEIGHTED\t\t%.2f\t%.2f\t\t%.0f\n", pr.first.name.c_str(), kTypes[jt].k, kTypes[jt].nt, a.p50, a.p99, a.bytes);
        }
}

}  // namespace

#ifndef X14_NO_MAIN
int main(int argc, char** argv) {
    clean_env_or_reexec(argv);
    std::string dir = ".", configs = "P8,C20,P16s,L28";
    int samples = 1500, warm = 3000;
    double gap_us = 200;
    bool thp = false, verify = true, preflight_only = false, force = false, full_load = false;
    double floor_gib = 2.0;
    uint64_t seed = 1113;
    for (int i = 1; i < argc; ++i) {
        const std::string a = argv[i];
        auto val = [&]() -> std::string { if (i + 1 >= argc) die("%s needs a value", a.c_str()); return argv[++i]; };
        if (a == "--dir") dir = val();
        else if (a == "--out") g_out_path = val();
        else if (a == "--configs") configs = val();
        else if (a == "--samples") samples = std::max(50, std::atoi(val().c_str()));
        else if (a == "--warmup") warm = std::max(0, std::atoi(val().c_str()));
        else if (a == "--gap-us") gap_us = std::max(0.0, std::atof(val().c_str()));
        else if (a == "--thp") thp = val() == "on";
        else if (a == "--mem-floor-gib") floor_gib = std::atof(val().c_str());
        else if (a == "--seed") seed = std::strtoull(val().c_str(), nullptr, 10);
        else if (a == "--no-verify") verify = false;
        else if (a == "--preflight-only") preflight_only = true;
        else if (a == "--full-load") full_load = true;
        else if (a == "--force") force = true;
        else if (a == "--help" || a == "-h") {
            std::printf("usage: x14bench [--dir DIR] [--out FILE] [--configs P8,C20,P16s,L28] [--samples 1500] [--warmup 3000]\n"
                        "                [--gap-us 200] [--thp off|on] [--mem-floor-gib 2] [--seed 1113] [--no-verify]\n"
                        "                [--preflight-only [--full-load]] [--force]\n");
            return 0;
        } else die("unknown argument %s (--help)", a.c_str());
    }
    setvbuf(stdout, nullptr, _IOLBF, 0);
    if (!g_out_path.empty()) {
        FILE* t = std::fopen((g_out_path + ".partial").c_str(), "w");
        if (t == nullptr) { std::fprintf(stderr, "x14bench: cannot write %s\n", g_out_path.c_str()); return 3; }
        std::fclose(t);
    }
    char tbuf[64];
    const time_t now = time(nullptr);
    strftime(tbuf, sizeof tbuf, "%Y-%m-%d %H:%M:%S %z", localtime(&now));
    outf("%s - X14 i7 expert-kernel benchmark (CPU expert path of the served Strata engine, AVX2 only)\n", kVersion);
    outf("run at %s; mode: %s\n", tbuf, preflight_only ? "PREFLIGHT ONLY (correctness, no timing)" : "full (preflight + timing)");
    outf("command line:");
    for (int i = 0; i < argc; ++i) outf(" %s", argv[i]);
    outf("\n");

    outf("\n--- build\n");
    outf("binary sha256 %s (this file: /proc/self/exe)\n", sha256_file("/proc/self/exe").c_str());
    outf("%s\n", X14_BUILD_INFO);

    // ---- machine and topology
    const Topo topo = detect_topology();
    outf("\n--- machine\n");
    outf("CPU: %s (%s family %u model 0x%x stepping %u); %s\n", topo.brand.c_str(), topo.vendor.c_str(), topo.family, topo.model,
         topo.stepping, topo.kernel.c_str());
    outf("environment: %s; logical CPUs allowed %zu (%s); physical cores %zu\n", topo.wsl ? "WSL (Windows Subsystem for Linux)" : "Linux",
         topo.allowed.size(), cpulist(topo.allowed).c_str(), topo.cores.size());
    outf("P/E: %s\n", topo.pe_method.c_str());
    {
        std::vector<int> pc, ec, uc;
        for (const PCore& c : topo.cores) (c.kind == 'P' ? pc : c.kind == 'E' ? ec : uc).push_back(c.threads[0]);
        outf("physical cores (first logical CPU): P %zu [%s], E %zu [%s], unknown %zu [%s]\n", pc.size(), cpulist(pc).c_str(), ec.size(),
             cpulist(ec).c_str(), uc.size(), cpulist(uc).c_str());
        if (topo.hybrid) {
            std::string ty;
            for (const LCpu& l : topo.cpus) {
                char b[48];
                std::snprintf(b, sizeof b, "%s%d:%s%s", ty.empty() ? "" : " ", l.cpu, l.type == 0x40 ? "P" : l.type == 0x20 ? "E" : "?",
                              l.cap >= 0 ? ("/" + std::to_string(l.cap)).c_str() : "");
                ty += b;
            }
            outf("per logical CPU (CPUID 0x1A type / cpu_capacity): %s\n", ty.c_str());
        }
    }
    outf("process priority (nice): %d\n", getpriority(PRIO_PROCESS, 0));
    outf("RAM: MemTotal %ld MiB, MemAvailable %ld MiB, SwapTotal %ld MiB, SwapFree %ld MiB; cpufreq governor: %s; SMT: %s\n",
         meminfo_kb("MemTotal") / 1024, meminfo_kb("MemAvailable") / 1024, meminfo_kb("SwapTotal") / 1024, meminfo_kb("SwapFree") / 1024,
         slurp("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor").empty() ? "n/a" : slurp("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor").c_str(),
         slurp("/sys/devices/system/cpu/smt/control").empty() ? "n/a" : slurp("/sys/devices/system/cpu/smt/control").c_str());

    // ---- ISA path
    ggml_cpu_init();
    const cpu::CpuFeatures hw = cpu::cpu_features();
    outf("\n--- ISA path\n");
    outf("engine probes: cpu_avx2_ok %d, cpu_avx512_ok %d (forced off: STRATA_FORCE_AVX2=1; no AVX-512 code is in this binary), "
         "cpu_avxvnni_ok %d (VEX-encoded AVX-VNNI), cpu_gather_fast %d, isa cap %d\n",
         (int) cpu::cpu_avx2_ok(), (int) cpu::cpu_avx512_ok(), (int) cpu::cpu_avxvnni_ok(), (int) cpu::cpu_gather_fast(), cpu::cpu_isa_cap());
    outf("this CPU's own AVX-512: F %d BW %d VL %d VNNI %d VBMI %d (unused either way)\n", (int) hw.avx512f, (int) hw.avx512bw,
         (int) hw.avx512vl, (int) hw.avx512_vnni, (int) hw.avx512_vbmi);
    outf("ggml-cpu as compiled: AVX %d AVX2 %d FMA %d F16C %d BMI2 %d AVX_VNNI %d AVX512 %d\n", ggml_cpu_has_avx(), ggml_cpu_has_avx2(),
         ggml_cpu_has_fma(), ggml_cpu_has_f16c(), ggml_cpu_has_bmi2(), ggml_cpu_has_avx_vnni(), ggml_cpu_has_avx512());
    outf("engine switches: all at their defaults (no STRATA_*/GGML_* from the caller%s%s); arithmetic = Default (the daily decode's)\n",
         g_dropped_env.empty() ? "" : "; dropped: ", g_dropped_env.c_str());
    if (!cpu::cpu_avx2_ok()) die("this CPU has no AVX2 + FMA + F16C: the benchmark needs them");
    if (cpu::cpu_avx512_ok()) die("cpu_avx512_ok() is true: the forced AVX2 dispatch did not take");

    // ---- fixture
    Fixture fx = load_manifest(dir);
    outf("\n--- fixture\n");
    for (const std::string& h : fx.header) outf("%s\n", h.c_str());
    outf("manifest sha256 %s; %zu experts in %zu files, %.3f GiB of expert weights\n", fx.manifest_sha.c_str(), fx.ex.size(),
         fx.files.size(), [&] { double b = 0; for (auto& e : fx.ex) b += (double) e.bytes; return b / 1073741824.0; }());
    for (const FileRec& r : fx.files) outf("  file %s %llu B sha256 %s\n", r.name.c_str(), (unsigned long long) r.size, r.sha.c_str());
    double wsum = 0;
    for (const LayerRec& L : fx.layers) wsum += L.w;
    std::vector<double> wf(fx.fmt_names.size(), 0), wu(fx.fmt_names.size(), 0);
    std::vector<int> nfe(fx.fmt_names.size(), 0);
    std::vector<uint64_t> nfb(fx.fmt_names.size(), 0);
    for (const LayerRec& L : fx.layers) { wf[(size_t) L.fmt] += L.w / wsum; wu[(size_t) L.fmt] += 1.0 / 48; }
    for (const ExpRec& e : fx.ex) { nfe[(size_t) fx.layers[(size_t) e.l].fmt]++; nfb[(size_t) fx.layers[(size_t) e.l].fmt] += e.bytes; }
    outf("format coverage (gate-up / down; every routed-expert format of this model):\n");
    outf("  %-16s %-26s %7s %8s %9s %10s %10s\n", "format", "layers", "experts", "MiB", "blob MB", "CPU share", "per layer");
    for (size_t f = 0; f < fx.fmt_names.size(); ++f) {
        std::string ls;
        for (int l : fx.fmt_layers[f]) ls += (ls.empty() ? "" : ",") + std::to_string(l);
        if (ls.size() > 26) ls = std::to_string(fx.fmt_layers[f].size()) + " layers";
        outf("  %-16s %-26s %7d %8.0f %9.3f %9.1f%% %9.1f%%\n", fx.fmt_names[f].c_str(), ls.c_str(), nfe[f], nfb[f] / 1048576.0,
             fx.layers[(size_t) fx.fmt_layers[f][0]].blob / 1e6, 100 * wf[f], 100 * wu[f]);
    }
    outf("  (CPU share = the format's share of CPU-served routed entries, per-layer weights from the manifest; per layer = each layer equal)\n");

    // ---- dispatch per format
    outf("\nkernels the engine's dispatch takes here (input: q8_K rows, %d B per token row, quantized before the timed region):\n",
         (int) ggml_row_size(GGML_TYPE_Q8_K, H));
    for (size_t f = 0; f < fx.fmt_names.size(); ++f) {
        const cpu::NativeFmt& nf = fx.layers[(size_t) fx.fmt_layers[f][0]].nf;
        outf("  %-16s gate/up 1 row: %s\n", fx.fmt_names[f].c_str(), kernel_gu(nf, 1).c_str());
        outf("  %-16s gate/up 2 rows: %s\n", "", kernel_gu(nf, 2).c_str());
        outf("  %-16s hidden quant: %s\n", "", kernel_hq(nf).c_str());
        outf("  %-16s down 1 row: %s; 2 rows: %s\n", "", kernel_down(nf, 1).c_str(), kernel_down(nf, 2).c_str());
    }
    outf("  AVX2 i-quant row variant, this (main) thread: %s\n", variant_str(cpu::iq256_variant()).c_str());

    // ---- load
    std::vector<int> probe;
    for (size_t f = 0; f < fx.fmt_names.size(); ++f) {
        const int l = fx.fmt_layers[f][0];
        int got = 0;
        for (const ExpRec& e : fx.ex)
            if (e.l == l && got < 3) { probe.push_back(e.idx); ++got; }
        if (got < 3) die("format %s has fewer than 3 experts", fx.fmt_names[f].c_str());
    }
    const long floor_kb = (long) (floor_gib * 1048576.0);
    if (preflight_only && !full_load) {
        load_some(fx, dir, probe);
        outf("\nloaded only the %zu preflight experts (--preflight-only)\n", probe.size());
    } else {
        const long ma = meminfo_kb("MemAvailable");
        const long need = (long) (fx.arena_bytes / 1024) + floor_kb + 512 * 1024;
        if (ma >= 0 && ma < need && !force)
            die("MemAvailable %ld MiB < %ld MiB (the experts %llu MiB + floor %.1f GiB + 0.5 GiB); free memory or pass --force", ma / 1024,
                need / 1024, (unsigned long long) (fx.arena_bytes >> 20), floor_gib);
        load_arena(fx, dir, thp, verify);
        outf("\nloaded: %s\n%s\n%s\n", g_load_note.c_str(), g_mlock_note.c_str(), g_thp_note.c_str());
        outf("MemAvailable after loading: %ld MiB; expert pages not resident (mincore): %ld of %llu\n", meminfo_kb("MemAvailable") / 1024,
             arena_nonresident(fx), (unsigned long long) ((fx.arena_bytes + 4095) / 4096));
    }
    flush_out();

    // ---- activations, one pool per format (the formats' activation type is q8_K for every format here)
    std::vector<ActPool> acts;
    for (size_t f = 0; f < fx.fmt_names.size(); ++f) acts.push_back(make_acts(fx.layers[(size_t) fx.fmt_layers[f][0]].nf, 64, seed + 17 * f));

    // ---- correctness
    outf("\n--- correctness preflight (per format: 2 real experts, 2 token rows)\n");
    outf("reference: gate/up/down weights dequantized by ggml-base's to_float, the same q8_K input dequantized, sums in float64.\n"
         "S1 = gate/up+SwiGLU rows vs the reference; S2 = down rows vs the reference on the engine's own quantized hidden;\n"
         "E2E = the whole expert vs a float64 reference with an UNquantized hidden (includes the 8-bit hidden quantization).\n"
         "tolerance (rel. L2): S1, S2 <= %.0e (integer block sums are exact; only float accumulation order differs), E2E <= %.0e;\n"
         "pool = the engine's ExpertPool (2 experts in one job) must be bitwise the direct stage calls.\n", kStageTol, kE2eTol);
    const std::vector<Check> chk = preflight(fx, probe, acts);
    outf("  %-16s %-12s %-19s %-19s %-19s %-9s %-16s %s\n", "format", "layer:expert", "S1 (1 row/2 rows)", "S2 (1/2)", "E2E (1/2)",
         "1 vs 2", "pool==direct", "result");
    bool all_ok = true;
    for (const Check& c : chk) {
        char ex[32], s1[40], s2[40], e2[40], n12[24], pb[40];
        std::snprintf(ex, sizeof ex, "%d:%d,%d", c.layer, c.e0, c.e1);
        std::snprintf(s1, sizeof s1, "%.1e/%.1e", c.s1[0], c.s1[1]);
        std::snprintf(s2, sizeof s2, "%.1e/%.1e", c.s2[0], c.s2[1]);
        std::snprintf(e2, sizeof e2, "%.1e/%.1e", c.e2e[0], c.e2e[1]);
        std::snprintf(n12, sizeof n12, "%.1e", c.nt12);
        std::snprintf(pb, sizeof pb, "%s/%s", c.pool_bitwise[0] ? "yes" : "NO", c.pool_bitwise[1] ? "yes" : "NO");
        outf("  %-16s %-12s %-19s %-19s %-19s %-9s %-16s %s\n", c.fmt.c_str(), ex, s1, s2, e2, n12, pb, c.pass ? "PASS" : "FAIL");
        all_ok = all_ok && c.pass;
    }
    outf("  (1 vs 2 = max |out(1-row path) - out(2-row path)| / max |out| for the same token: ggml's one-token dot and Strata's\n"
         "   multi-token rows sum in a different order, by design - info, not a check)\n");
    outf("CORRECTNESS: %s\n", all_ok ? "PASS (every format)" : "FAIL");
    flush_out();
    if (!all_ok && !force) die("correctness failed: no timing (use --force to time anyway)");

    // ---- plan
    std::vector<std::string> want = split(configs, ',');
    std::vector<Cfg> cfgs = make_configs(topo, want);
    bool c20 = false;
    for (const Cfg& c : cfgs) c20 = c20 || (c.name == "C20" && c.ok);
    if (!c20 && std::find(want.begin(), want.end(), "C20") != want.end()) {   // stand-in: every physical core
        const std::vector<Cfg> extra = make_configs(topo, {"CALL"});
        size_t at = 0;
        while (at < cfgs.size() && cfgs[at].name != "C20") ++at;
        cfgs.insert(cfgs.begin() + (long) std::min(at + 1, cfgs.size()), extra[0]);
    }
    const Plan plan = make_plan(fx, samples, warm, seed);
    outf("\n--- timing plan\n");
    outf("job types: 1/2/3 distinct experts of one layer x 1/2 token rows (the job's rows, shared by its experts);\n"
         "per config %d timed jobs = 6 types x %zu formats x %d samples, interleaved in one seeded random order (seed %llu),\n"
         "after %d untimed warm-up jobs; the same job sequence for every config.\n",
         (int) plan.timed.size(), fx.fmt_names.size(), samples, (unsigned long long) seed, warm);
    outf("expert rotation: each format cycles through its experts in a shuffled order (layer chosen in proportion to its\n"
         "experts, then the layer's own shuffled cycle); a job never reuses an expert of the job before (%ld cases), and\n"
         "between two uses of one expert at least %.0f MiB of other experts are read (1st percentile %.0f MiB).\n",
         plan.reuse_imm, plan.reuse_min_mib, plan.reuse_p1_mib);
    outf("configs:\n");
    for (const Cfg& c : cfgs)
        outf("  %-5s %s: %s\n", c.name.c_str(), c.ok ? ("CPUs " + cpulist(c.cpus)).c_str() : "UNAVAILABLE", c.ok ? c.what.c_str() : c.why.c_str());
    flush_out();

    {
        // self-test of the job runner the timing uses (no latency is measured or printed): every job type of every format
        // through a pinned ExpertPool on up to 4 cores, outputs bitwise against the direct stage calls
        std::vector<int> st;
        for (const PCore& pc : topo.cores) if (st.size() < 4) st.push_back(pc.threads[0]);
        set_self_mask(topo.allowed);
        cpu::set_pool_cores(std::vector<int>(st.begin() + 1, st.end()));
        long n = 0, bad = 0;
        {
            cpu::ExpertPool pool((int) st.size() - 1, true, true, cpu::PoolAffinity::All, 0);
            pin_self(st[0]);
            std::unique_ptr<JobRunner> runner(new JobRunner(fx, acts));
            for (size_t f = 0; f < fx.fmt_names.size(); ++f)
                for (int jt = 0; jt < 6; ++jt) {
                    Job j;
                    j.jt = jt;
                    j.fmt = (int) f;
                    j.k = kTypes[jt].k;
                    j.nt = kTypes[jt].nt;
                    j.layer = fx.ex[(size_t) probe[3 * f]].l;
                    for (int q = 0; q < j.k; ++q) j.ex[q] = probe[3 * f + (size_t) q];
                    j.a0 = (int) (7 * f + 3 * jt) % 62;
                    (void) runner->run(pool, j);
                    const LayerRec& L = fx.layers[(size_t) j.layer];
                    const void* act[2] = {acts[f].q[(size_t) j.a0].data(), acts[f].q[(size_t) (j.a0 + 1)].data()};
                    static float ff[2][FF], want_out[2][H];
                    for (int q = 0; q < j.k; ++q) {
                        engine_expert(L.nf, fx.ex[(size_t) j.ex[q]].ptr, act, j.nt, ff, want_out, nullptr);
                        for (int t = 0; t < j.nt; ++t) {
                            bool fin = true;
                            for (int x = 0; x < H; ++x) fin = fin && std::isfinite(runner->out[q][t][x]);
                            if (!fin || std::memcmp(runner->out[q][t], want_out[t], sizeof(float) * H) != 0) ++bad;
                        }
                    }
                    ++n;
                }
        }
        set_self_mask(topo.allowed);
        outf("\njob-runner self-test (the timing's code path, pool pinned to CPUs %s, no latency measured): %ld jobs (6 types x %zu formats),\n"
             "  %ld output rows differ from the direct stage calls or are not finite -> %s\n", cpulist(st).c_str(), n, fx.fmt_names.size(), bad,
             bad == 0 ? "PASS" : "FAIL");
        flush_out();
        if (bad != 0 && !force && !preflight_only) die("the job-runner self-test failed: no timing (use --force to time anyway)");
        if (preflight_only) {
            outf("\n(preflight only: no timing was run)\n");
            flush_out();
            return all_ok && bad == 0 ? 0 : 1;
        }
    }

    // ---- run
    std::vector<std::pair<Cfg, RunResult>> runs;
    for (const Cfg& c : cfgs) {
        if (!c.ok) continue;
        RunResult rr = run_config(fx, topo, c, plan, acts, gap_us, floor_kb);
        runs.push_back({c, std::move(rr)});
        report_config(fx, plan, runs.back().second, wf, wu);
        flush_out();
    }
    report_summary(fx, plan, runs, wf);
    outf("\nend %s\n", kVersion);
    flush_out();
    if (!g_out_path.empty()) std::fprintf(stderr, "\nresults written to %s\n", g_out_path.c_str());
    return 0;
}
#endif  // X14_NO_MAIN
