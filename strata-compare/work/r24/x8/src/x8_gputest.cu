// x8_gputest.cu - r24 X8 (Karl's engine-speed round, 2026-11-13): the standalone GPU test of the packed HC read.
//
// Built at the desk (build.sh); RUN ONLY IN A GAP, on the RTX 5080, with 8080 stopped. Before any CUDA call it refuses
// (exit 3) when MemAvailable < 12 GiB, when the 5080 is not found exactly once, or when any process other than the
// display server's graphics context (Xorg) holds the 5080; it then makes only the 5080 visible to CUDA.
//
// The reference is the served read itself: fused_gr_read_multi with STRATA_GR_FORK=1 from ref/fused_gr.cu.o - the A0
// engine build's object of strata-r24diag's src/kernels/cuda/fused_gr.cu (served recipe, sm_89 + sm_120), LINKED
// UNCHANGED (build.sh checks its 12 fork kernels' SASS in this binary byte for byte). Per-kernel handles of the fork
// kernels (attribution timing, attributes) come from the kernel nodes of a captured served read, not from symbols.
//
// Inputs (from the manifest x8_pack.py wrote): the GGUF's 290 BF16 HC tensors + 97 F32 HC norms (read once each,
// CRC32-checked, dropped from the page cache) and the pack file (CRC32 per tensor + its sha256), uploaded as ONE pooled
// device allocation (X1's allocation rule).
//   (a) weight round trip on the GPU: every value of all 290 packed tensors rebuilt by the read's own decoder and lane
//       maps (x8::roundtrip) and compared with the GGUF's BF16; the escapes it met counted against the pack's.
//   (b) output equality: served read vs x8::read_multi, widths 1-8, every real shape (96 per-layer reads with packed
//       down/up + BF16 inject; the final mixer, output_hc_*, no inject), pending write off/on, two activation seeds;
//       every output float (R_out, inject_out, lo, rs, mixed) compared bitwise.
//   (c) timing: one decode window's 96 per-layer reads (pending write on, verify.cpp's inject ping-pong) as one CUDA
//       graph per width and read, interleaved rounds (alternating order, rotating widths), CUDA events around each
//       graph; the two chains are compared bitwise afterwards; then down-only / up-only graphs (attribution).
//       Registers / spills / occupancy for every kernel (cudaFuncGetAttributes + the occupancy API).
// Exit: 0 = every equality check passed (PASS), 1 = an equality check failed (FAIL), 2 = error, 3 = refused.
#include "x8_packed_gr.hpp"

#include <cuda_runtime.h>
#include <nvml.h>
#include <openssl/evp.h>
#include <zlib.h>

#include <dlfcn.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <unistd.h>

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdarg>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <functional>
#include <map>
#include <random>
#include <sstream>
#include <string>
#include <vector>

#ifndef X8_BUILD_ID
#define X8_BUILD_ID "unknown"
#endif

namespace strata::kernels {
// fused_gr.cu.o's one outside symbol (its profile stamp); reached only with a stamp buffer, which this test never passes
void gpu_stamp(unsigned long long*, int, void*) {
    std::fprintf(stderr, "x8_gputest: gpu_stamp was called - no profile buffer is ever passed\n");
    std::abort();
}
}  // namespace strata::kernels

namespace x8t {
namespace sk = strata::kernels;
namespace x8 = strata::kernels::x8;
constexpr int kPass = 0, kFail = 1, kError = 2, kRefused = 3;
constexpr long long kFloorKB = 12LL * 1024 * 1024;   // the standing MemAvailable floor, 12 GiB
constexpr int kD = 10240, kN = 2560, kHC = 4, kLR = 320, kMaxT = 8, kReads = 96;
constexpr int kDownThreads = 288, kUpThreads = 256, kDownGrid = 80, kUpGrid = 160;   // the fork's launch shapes
static_assert(sk::kFusedGrMaxT == kMaxT, "widths 1-8");

FILE* g_out = nullptr;
const auto g_t0 = std::chrono::steady_clock::now();
double secs() { return std::chrono::duration<double>(std::chrono::steady_clock::now() - g_t0).count(); }

void say(const char* fmt, ...) {
    char buf[16384];
    va_list ap;
    va_start(ap, fmt);
    std::vsnprintf(buf, sizeof buf, fmt, ap);
    va_end(ap);
    std::fputs(buf, stdout);
    std::fflush(stdout);
    if (g_out) { std::fputs(buf, g_out); std::fflush(g_out); }
}
const char* result_word(int code) {
    return code == kPass ? "PASS" : code == kFail ? "FAIL" : code == kRefused ? "REFUSED" : "ERROR";
}
bool g_result_done = false;
// The one result line, always the run's last line, in one stable format:
//   X8 RESULT: PASS|FAIL|ERROR|REFUSED (exit N)        optionally followed by "; " and a one-line note
void result_line(int code, std::string note) {
    for (char& ch : note)
        if (ch == '\n' || ch == '\r') ch = ' ';
    say("X8 RESULT: %s (exit %d)%s%s\n", result_word(code), code, note.empty() ? "" : "; ", note.c_str());
    g_result_done = true;
}
// An exit() this test did not choose - fused_gr.cu.o's own argument / launch checks call exit(1), x8::read_multi's
// exit(2), each after a message on stderr - still ends with a result line and exit 2 (never a bare exit 1 = FAIL).
void exit_guard() {
    if (g_result_done) return;
    say("\nERROR: the process exited early (an exit() inside the served object or the x8 read; its message is on stderr)\n");
    result_line(kError, "early exit inside the served object or the x8 read");
    if (g_out) std::fflush(g_out);
    std::fflush(stdout);
    _exit(kError);
}
[[noreturn]] void die(int code, const char* fmt, ...) {
    char buf[4096];
    va_list ap;
    va_start(ap, fmt);
    std::vsnprintf(buf, sizeof buf, fmt, ap);
    va_end(ap);
    say("\n%s: %s\n", result_word(code), buf);
    result_line(code, buf);
    if (g_out) { std::fclose(g_out); g_out = nullptr; }
    std::exit(code);
}
#define CK(x)                                                                                                       \
    do {                                                                                                            \
        const cudaError_t e_ = (x);                                                                                 \
        if (e_ != cudaSuccess) x8t::die(x8t::kError, "%s:%d %s: %s", __FILE__, __LINE__, #x, cudaGetErrorString(e_)); \
    } while (0)

long long memavail_kb() {
    FILE* f = std::fopen("/proc/meminfo", "r");
    if (!f) return -1;
    char line[256];
    long long v = -1;
    while (std::fgets(line, sizeof line, f))
        if (std::sscanf(line, "MemAvailable: %lld kB", &v) == 1) break;
    std::fclose(f);
    return v;
}

// ---------------------------------------------------------------- NVML (dlopen; no CUDA call before the checks)
struct Nvml {
    void* h = nullptr;
    nvmlReturn_t (*init)() = nullptr;
    nvmlReturn_t (*count)(unsigned*) = nullptr;
    nvmlReturn_t (*handle)(unsigned, nvmlDevice_t*) = nullptr;
    nvmlReturn_t (*name)(nvmlDevice_t, char*, unsigned) = nullptr;
    nvmlReturn_t (*uuid)(nvmlDevice_t, char*, unsigned) = nullptr;
    nvmlReturn_t (*pci)(nvmlDevice_t, nvmlPciInfo_t*) = nullptr;
    nvmlReturn_t (*compute)(nvmlDevice_t, unsigned*, nvmlProcessInfo_t*) = nullptr;
    nvmlReturn_t (*graphics)(nvmlDevice_t, unsigned*, nvmlProcessInfo_t*) = nullptr;
    nvmlReturn_t (*mem)(nvmlDevice_t, nvmlMemory_t*) = nullptr;
    nvmlReturn_t (*mem2)(nvmlDevice_t, nvmlMemory_v2_t*) = nullptr;
    nvmlReturn_t (*clock)(nvmlDevice_t, nvmlClockType_t, unsigned*) = nullptr;
    nvmlReturn_t (*temp)(nvmlDevice_t, nvmlTemperatureSensors_t, unsigned*) = nullptr;
    nvmlReturn_t (*power)(nvmlDevice_t, unsigned*) = nullptr;
    nvmlReturn_t (*pstate)(nvmlDevice_t, nvmlPstates_t*) = nullptr;
    nvmlReturn_t (*reasons)(nvmlDevice_t, unsigned long long*) = nullptr;
    nvmlDevice_t dev{};
    template <typename F> void sym(F& f, const char* s) { f = reinterpret_cast<F>(dlsym(h, s)); }
    bool load() {
        h = dlopen("libnvidia-ml.so.1", RTLD_NOW | RTLD_LOCAL);
        if (!h) return false;
        sym(init, "nvmlInit_v2"); sym(count, "nvmlDeviceGetCount_v2"); sym(handle, "nvmlDeviceGetHandleByIndex_v2");
        sym(name, "nvmlDeviceGetName"); sym(uuid, "nvmlDeviceGetUUID"); sym(pci, "nvmlDeviceGetPciInfo_v3");
        sym(compute, "nvmlDeviceGetComputeRunningProcesses_v3"); sym(graphics, "nvmlDeviceGetGraphicsRunningProcesses_v3");
        sym(mem, "nvmlDeviceGetMemoryInfo"); sym(mem2, "nvmlDeviceGetMemoryInfo_v2"); sym(clock, "nvmlDeviceGetClockInfo"); sym(temp, "nvmlDeviceGetTemperature");
        sym(power, "nvmlDeviceGetPowerUsage"); sym(pstate, "nvmlDeviceGetPerformanceState");
        sym(reasons, "nvmlDeviceGetCurrentClocksEventReasons");
        return init && count && handle && name && uuid && pci && compute && graphics && mem;
    }
};
Nvml g_nv;
unsigned g_bus = 0, g_domain = 0;   // the 5080's PCI location (NVML), checked against CUDA's device 0

std::string comm_of(unsigned pid) {
    char p[64];
    std::snprintf(p, sizeof p, "/proc/%u/comm", pid);
    FILE* f = std::fopen(p, "r");
    if (!f) return "?";
    char b[64] = {0};
    if (!std::fgets(b, sizeof b, f)) b[0] = 0;
    std::fclose(f);
    std::string s(b);
    while (!s.empty() && (s.back() == '\n' || s.back() == '\r')) s.pop_back();
    return s;
}

std::vector<nvmlProcessInfo_t> procs(bool graphics, nvmlDevice_t d, bool& ok) {
    unsigned n = 0;
    auto f = graphics ? g_nv.graphics : g_nv.compute;
    nvmlReturn_t r = f(d, &n, nullptr);
    std::vector<nvmlProcessInfo_t> v;
    ok = true;
    if (r == NVML_SUCCESS) return v;
    if (r != NVML_ERROR_INSUFFICIENT_SIZE) { ok = false; return v; }
    v.resize(n + 16);
    n = (unsigned) v.size();
    r = f(d, &n, v.data());
    if (r != NVML_SUCCESS) { ok = false; v.clear(); return v; }
    v.resize(n);
    return v;
}

std::string gpu_state() {
    unsigned sm = 0, memc = 0, t = 0, p = 0;
    nvmlPstates_t ps = NVML_PSTATE_UNKNOWN;
    unsigned long long rs = 0;
    if (g_nv.clock) { g_nv.clock(g_nv.dev, NVML_CLOCK_SM, &sm); g_nv.clock(g_nv.dev, NVML_CLOCK_MEM, &memc); }
    if (g_nv.temp) g_nv.temp(g_nv.dev, NVML_TEMPERATURE_GPU, &t);
    if (g_nv.power) g_nv.power(g_nv.dev, &p);
    if (g_nv.pstate) g_nv.pstate(g_nv.dev, &ps);
    if (g_nv.reasons) g_nv.reasons(g_nv.dev, &rs);
    char b[256];
    std::snprintf(b, sizeof b, "SM %u MHz, memory %u MHz, %u C, %.1f W, P%d, clock-event reasons 0x%llx", sm, memc, t,
                  p / 1000.0, (int) ps, rs);
    return b;
}

// The gap's lock: held (flock or POSIX, per /proc/locks: maj:min:inode in hex:hex:decimal) by a process other than this
// one, waiters ("->") not counted. Read-only: the test never takes the lock itself.
constexpr const char* kLockPath = "/home/USER/ai-speed-testing/strata-compare/tmp/gpu-test.lock";
bool lock_held_by_other(const char* path, std::string& who) {
    struct stat st;
    if (stat(path, &st) != 0) { who = "no lock file"; return false; }
    FILE* f = std::fopen("/proc/locks", "r");
    if (!f) { who = "/proc/locks unreadable"; return false; }
    char line[512];
    bool held = false;
    while (std::fgets(line, sizeof line, f)) {
        if (std::strstr(line, "->") != nullptr) continue;
        char type[32] = {0}, mode[32] = {0}, rw[32] = {0};
        long pid = 0;
        unsigned maj = 0, mnr = 0;
        unsigned long ino = 0;
        if (std::sscanf(line, "%*d: %31s %31s %31s %ld %x:%x:%lu", type, mode, rw, &pid, &maj, &mnr, &ino) != 7) continue;
        if (ino == (unsigned long) st.st_ino && maj == major(st.st_dev) && mnr == minor(st.st_dev) && pid != (long) getpid()) {
            char b[128];
            std::snprintf(b, sizeof b, "pid %ld (%s %s %s)", pid, type, mode, rw);
            who = b;
            held = true;
            break;
        }
    }
    std::fclose(f);
    if (!held) who = "nobody";
    return held;
}
bool g_lock_override = false;

// Refuses unless it runs inside a gap (the gap's lock held by another process), MemAvailable is above the floor, exactly one
// RTX 5080 exists and nothing but Xorg's graphics context holds it; returns its UUID.
std::string preflight() {
    const long long ma = memavail_kb();
    say("preflight: MemAvailable %lld MiB (floor 12288 MiB)\n", ma / 1024);
    if (ma < kFloorKB) die(kRefused, "MemAvailable %lld MiB < 12 GiB", ma / 1024);
    if (g_lock_override) {
        say("preflight: lock check skipped (--i-hold-the-lock, for the gap driver only)\n");
    } else {
        std::string who;
        if (!lock_held_by_other(kLockPath, who))
            die(kRefused, "%s is not held by another process (%s): not inside a gap", kLockPath, who.c_str());
        say("preflight: %s held by %s (a gap is open)\n", kLockPath, who.c_str());
    }
    if (!g_nv.load()) die(kRefused, "libnvidia-ml.so.1 or a needed NVML function is missing");
    if (g_nv.init() != NVML_SUCCESS) die(kRefused, "nvmlInit failed");
    unsigned n = 0;
    if (g_nv.count(&n) != NVML_SUCCESS) die(kRefused, "nvmlDeviceGetCount failed");
    int pick = -1;
    std::string uuid;
    for (unsigned i = 0; i < n; ++i) {
        nvmlDevice_t d;
        if (g_nv.handle(i, &d) != NVML_SUCCESS) continue;
        char nm[NVML_DEVICE_NAME_V2_BUFFER_SIZE] = {0}, uu[NVML_DEVICE_UUID_V2_BUFFER_SIZE] = {0};
        g_nv.name(d, nm, sizeof nm);
        g_nv.uuid(d, uu, sizeof uu);
        nvmlPciInfo_t pi{};
        g_nv.pci(d, &pi);
        bool okc = false, okg = false;
        const auto pc = procs(false, d, okc), pg = procs(true, d, okg);
        // VRAM in use: NVML v2's `used` (allocations), not its `reserved` (driver / firmware); v1's used includes reserved
        nvmlMemory_t mi{};
        g_nv.mem(d, &mi);
        nvmlMemory_v2_t m2{};
        m2.version = nvmlMemory_v2;
        const bool v2 = g_nv.mem2 != nullptr && g_nv.mem2(d, &m2) == NVML_SUCCESS;
        const unsigned long long used_mib = (v2 ? m2.used : mi.used) >> 20, reserved_mib = v2 ? m2.reserved >> 20 : 0;
        say("preflight: GPU %u %s bus %s: %zu compute / %zu graphics processes; VRAM in use %llu MiB (%s), reserved %s%llu MiB\n",
            i, nm, pi.busId, pc.size(), pg.size(), used_mib, v2 ? "NVML v2 used" : "NVML v1 used, reserved included",
            v2 ? "" : "n/a ", reserved_mib);
        if (std::strstr(nm, "RTX 5080") == nullptr) continue;
        if (pick >= 0) die(kRefused, "more than one RTX 5080");
        pick = (int) i;
        uuid = uu;
        g_bus = pi.bus;
        g_domain = pi.domain;
        g_nv.dev = d;
        if (!okc || !okg) die(kRefused, "cannot list the processes on the 5080");
        if (!pc.empty()) die(kRefused, "process %u (%s) holds a compute context on the 5080", pc[0].pid, comm_of(pc[0].pid).c_str());
        for (const auto& p : pg) {
            const std::string c = comm_of(p.pid);
            say("preflight:   graphics process %u (%s), %llu MiB\n", p.pid, c.c_str(), (unsigned long long) (p.usedGpuMemory >> 20));
            if (c != "Xorg") die(kRefused, "process %u (%s) holds the 5080 (only Xorg's graphics context is allowed)", p.pid, c.c_str());
        }
        if (used_mib > 512) die(kRefused, "%llu MiB of the 5080 already in use (limit 512 MiB, reserved %llu MiB not counted)", used_mib, reserved_mib);
    }
    if (pick < 0) die(kRefused, "no RTX 5080 found");
    say("preflight: the 5080 is free (%s)\n", gpu_state().c_str());
    return uuid;
}

// ---------------------------------------------------------------- inputs
struct Tensor {
    std::string name, role;
    int ne0 = 0, ne1 = 0;
    long long gguf_off = 0, bytes = 0;
    uint32_t crc_orig = 0;
    bool packed = false;
    long long pack_off = 0, pack_bytes = 0;
    uint32_t crc_pack = 0;
    long long sm = 0, off = 0, hdr = 0, patch = 0, idx = 0, n_esc = 0;
    int tile = 0;
    size_t dev = 0;      // offset in the originals' (BF16) or the norms' pool
};
struct Inputs {
    std::string gguf, pack, pack_sha;
    long long gguf_size = 0, pack_size = 0;
    std::vector<Tensor> t;
    std::map<std::string, int> by_name;
};

Inputs read_manifest(const char* path) {
    std::FILE* f = std::fopen(path, "r");
    if (!f) die(kError, "cannot open the manifest %s", path);
    Inputs in;
    char line[4096];
    while (std::fgets(line, sizeof line, f)) {
        std::string s(line);
        while (!s.empty() && (s.back() == '\n' || s.back() == '\r')) s.pop_back();
        std::vector<std::string> c;
        std::stringstream ss(s);
        std::string x;
        while (std::getline(ss, x, '\t')) c.push_back(x);
        if (c.empty() || c[0].empty()) continue;
        if (c[0] == "# gguf" && c.size() >= 3) { in.gguf = c[1]; in.gguf_size = std::stoll(c[2]); continue; }
        if (c[0] == "# pack" && c.size() >= 4) { in.pack = c[1]; in.pack_size = std::stoll(c[2]); in.pack_sha = c[3]; continue; }
        if (c[0][0] == '#' || c[0] == "name") continue;
        if (c.size() != 17) die(kError, "manifest: bad line: %s", s.c_str());
        Tensor t;
        t.name = c[0]; t.role = c[1]; t.ne0 = std::stoi(c[2]); t.ne1 = std::stoi(c[3]);
        t.gguf_off = std::stoll(c[4]); t.bytes = std::stoll(c[5]); t.crc_orig = (uint32_t) std::stoul(c[6], nullptr, 16);
        t.packed = c[7] != "-";
        if (t.packed) {
            t.pack_off = std::stoll(c[7]); t.pack_bytes = std::stoll(c[8]); t.crc_pack = (uint32_t) std::stoul(c[9], nullptr, 16);
            t.sm = std::stoll(c[10]); t.off = std::stoll(c[11]); t.hdr = std::stoll(c[12]); t.patch = std::stoll(c[13]);
            t.idx = std::stoll(c[14]); t.n_esc = std::stoll(c[15]); t.tile = std::stoi(c[16]);
        }
        in.by_name[t.name] = (int) in.t.size();
        in.t.push_back(t);
    }
    std::fclose(f);
    if (in.gguf.empty() || in.pack.empty()) die(kError, "manifest: no gguf / pack line");
    return in;
}

void read_into(int fd, long long off, long long n, uint8_t* dst, const char* what) {
    long long got = 0;
    while (got < n) {
        const ssize_t r = pread(fd, dst + got, (size_t) (n - got), off + got);
        if (r <= 0) die(kError, "short read of %s at %lld", what, off + got);
        got += r;
    }
    posix_fadvise(fd, off, n, POSIX_FADV_DONTNEED);   // read once, then out of the page cache
}

long long fsize(const std::string& p) {
    struct stat st;
    return stat(p.c_str(), &st) == 0 ? (long long) st.st_size : -1;
}

std::string hex32(const unsigned char* md) {
    char hx[65];
    for (int i = 0; i < 32; ++i) std::snprintf(hx + 2 * i, 3, "%02x", md[i]);
    return hx;
}

std::string sha256_self() {
    int fd = open("/proc/self/exe", O_RDONLY);
    if (fd < 0) return "?";
    EVP_MD_CTX* c = EVP_MD_CTX_new();
    EVP_DigestInit_ex(c, EVP_sha256(), nullptr);
    std::vector<uint8_t> b(1 << 20);
    ssize_t r;
    while ((r = read(fd, b.data(), b.size())) > 0) EVP_DigestUpdate(c, b.data(), (size_t) r);
    close(fd);
    unsigned char md[32];
    unsigned ml = 0;
    EVP_DigestFinal_ex(c, md, &ml);
    EVP_MD_CTX_free(c);
    return hex32(md);
}

// ---------------------------------------------------------------- the test's own kernels (activations, comparisons)
__device__ __forceinline__ unsigned long long mix64(unsigned long long z) {
    z += 0x9E3779B97F4A7C15ull;
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
    return z ^ (z >> 31);
}
// T tokens of n values each (token k at a + k * stride), the same values into both copies: ~normal, a per-token scale
// 10^U(lo_e, hi_e), rare x24 outliers
__global__ void fill_tokens(float* a, float* b, int T, long long n, long long stride, unsigned long long seed, float lo_e, float hi_e) {
    const long long tot = (long long) T * n;
    for (long long i = blockIdx.x * (long long) blockDim.x + threadIdx.x; i < tot; i += (long long) gridDim.x * blockDim.x) {
        const int k = (int) (i / n);
        const long long j = i - (long long) k * n;
        const unsigned long long hk = mix64(seed * 0x100000001B3ull + (unsigned long long) k);
        const float scale = exp10f(lo_e + (hi_e - lo_e) * (float) (hk >> 40) * (1.0f / 16777216.0f));
        const unsigned long long h = mix64(seed ^ (0xA24BAED4963EE407ull * (unsigned long long) (i + 1)));
        float g = ((float) (h & 0xFFFF) + (float) ((h >> 16) & 0xFFFF) + (float) ((h >> 32) & 0xFFFF) + (float) (h >> 48)) *
                      (1.0f / 65536.0f) - 2.0f;
        g *= 1.7320508f * scale;
        if (h % 1009ull == 0ull) g *= 24.0f;
        a[(long long) k * stride + j] = g;
        b[(long long) k * stride + j] = g;
    }
}

constexpr int kRegions = 5;   // R (R_out), inject_out, lo, rs, mixed
struct CmpArgs { const uint32_t* a[kRegions]; const uint32_t* b[kRegions]; long long n[kRegions]; };
// per region: [mismatching floats, non-finite floats in the served read's output, non-zero floats in it]
__global__ void cmp_kernel(CmpArgs c, unsigned long long* out) {
    const int rg = blockIdx.y;
    unsigned bad = 0, nonfin = 0, nonzero = 0;
    for (long long i = blockIdx.x * (long long) blockDim.x + threadIdx.x; i < c.n[rg]; i += (long long) gridDim.x * blockDim.x) {
        const uint32_t x = c.a[rg][i], y = c.b[rg][i];
        bad += x != y;
        nonfin += (x & 0x7F800000u) == 0x7F800000u;
        nonzero += (x & 0x7FFFFFFFu) != 0u;
    }
    bad = __reduce_add_sync(0xffffffffu, bad);
    nonfin = __reduce_add_sync(0xffffffffu, nonfin);
    nonzero = __reduce_add_sync(0xffffffffu, nonzero);
    if ((threadIdx.x & 31) == 0) {
        if (bad) atomicAdd(out + 3 * rg, (unsigned long long) bad);
        if (nonfin) atomicAdd(out + 3 * rg + 1, (unsigned long long) nonfin);
        if (nonzero) atomicAdd(out + 3 * rg + 2, (unsigned long long) nonzero);
    }
}

// ---------------------------------------------------------------- activations / workspaces (one set = one read's)
struct State {
    float* base = nullptr;
    float *R = nullptr, *injA = nullptr, *injB = nullptr, *lo = nullptr, *rs = nullptr, *mixed = nullptr, *bo = nullptr,
          *scr = nullptr;
    size_t n_clear = 0;   // floats from base that a case clears (everything but the fork scratch)
};
State make_state() {
    State s;
    const size_t nR = (size_t) kMaxT * kD, nI = 64, nLo = (size_t) kMaxT * kLR, nRs = 64, nM = (size_t) kMaxT * kN,
                 nB = (size_t) kMaxT * kN, nS = (size_t) sk::kGrForkScratchFloats;
    const size_t tot = nR + 2 * nI + nLo + nRs + nM + nB + nS;
    CK(cudaMalloc(&s.base, tot * sizeof(float)));
    CK(cudaMemset(s.base, 0, tot * sizeof(float)));   // the fork's counters start at 0 (the engine's arenas are zeroed)
    float* p = s.base;
    s.R = p; p += nR; s.injA = p; p += nI; s.injB = p; p += nI; s.lo = p; p += nLo; s.rs = p; p += nRs;
    s.mixed = p; p += nM; s.bo = p; p += nB; s.scr = p;
    s.n_clear = (size_t) (s.scr - s.base);
    return s;
}

struct Shape {
    std::string name;
    const float* norm;
    const uint16_t *down, *up, *inject;   // BF16 originals (inject null: the final mixer)
    x8::Mat pd, pu;                         // packed down / up
};

// the verifier's FusedGrArgs for T tokens of state S (verify.cpp gr_read_group): prev / out = the inject ping-pong
void make_args(sk::FusedGrArgs* fa, int T, const State& S, const Shape& sh, bool apply, float* inj_prev, float* inj_out) {
    for (int t = 0; t < T; ++t) {
        sk::FusedGrArgs& a = fa[t];
        a = sk::FusedGrArgs{};
        a.R = S.R + (size_t) t * kD; a.R_out = S.R + (size_t) t * kD; a.apply = apply;
        a.bo_prev = S.bo + (size_t) t * kN; a.inj_prev = inj_prev + t * kHC;
        a.w_norm = sh.norm; a.w_down = sh.down; a.w_up = sh.up; a.w_inject = sh.inject;
        a.eps = 1e-6f;   // verify.cpp EPS
        a.lo = S.lo + (size_t) t * kLR; a.rs = S.rs + t * kHC;
        a.inject_out = inj_out + t * kHC; a.mixed = S.mixed + (size_t) t * kN;
    }
}

// The kernel launches one read makes, in launch order (down t0 = 0, 4, then up), with their launch parameters as the
// read's own dispatch set them: captured from the read into a graph (kept alive in `keep` until the caller has copied
// the parameters). Down / up are told apart by block size (288 / 256 threads, the same in both reads); a down launch's
// t0 is its second parameter in both.
struct Launch { cudaKernelNodeParams p; int t0; bool down; };
std::vector<Launch> capture_read(const std::function<void(cudaStream_t)>& f, cudaStream_t cap, std::vector<cudaGraph_t>& keep) {
    cudaGraph_t g;
    CK(cudaStreamBeginCapture(cap, cudaStreamCaptureModeRelaxed));
    f(cap);
    CK(cudaStreamEndCapture(cap, &g));
    keep.push_back(g);
    size_t n = 0;
    CK(cudaGraphGetNodes(g, nullptr, &n));
    std::vector<cudaGraphNode_t> nodes(n);
    CK(cudaGraphGetNodes(g, nodes.data(), &n));
    std::vector<Launch> v;
    for (auto nd : nodes) {
        cudaGraphNodeType ty;
        CK(cudaGraphNodeGetType(nd, &ty));
        if (ty != cudaGraphNodeTypeKernel) die(kError, "a captured read holds a non-kernel node (type %d)", (int) ty);
        Launch l{};
        CK(cudaGraphKernelNodeGetParams(nd, &l.p));
        l.down = l.p.blockDim.x == (unsigned) kDownThreads;
        if (!l.down && l.p.blockDim.x != (unsigned) kUpThreads) die(kError, "a captured read launched %u threads a block", l.p.blockDim.x);
        l.t0 = l.down ? *reinterpret_cast<const int*>(l.p.kernelParams[1]) : 1 << 20;
        v.push_back(l);
    }
    std::sort(v.begin(), v.end(), [](const Launch& a, const Launch& b) { return a.t0 < b.t0; });
    return v;
}

void attr(const char* name, const void* f, const void* fallback, int block, int grid, int sms, int max_warps) {
    cudaFuncAttributes a{};
    cudaError_t e = f ? cudaFuncGetAttributes(&a, f) : cudaErrorInvalidDeviceFunction;
    if (e != cudaSuccess && fallback != nullptr) {   // the X8 kernels' own symbols if a captured handle is not accepted
        cudaGetLastError();
        f = fallback;
        e = cudaFuncGetAttributes(&a, f);
    }
    int nb = 0;
    const cudaError_t e2 = e == cudaSuccess ? cudaOccupancyMaxActiveBlocksPerMultiprocessor(&nb, f, block, 0) : e;
    if (e != cudaSuccess || e2 != cudaSuccess) {
        cudaGetLastError();
        say("  %-14s attributes not available here (%s) - see build/res-usage.txt\n", name, cudaGetErrorString(e != cudaSuccess ? e : e2));
        return;
    }
    const int warps = nb * block / 32;
    say("  %-14s regs %3d  spill/local %4zu B  static smem %6zu B  params %5zu B | %3d threads: %d blocks/SM = %2d warps "
        "(%3.0f %%) | grid %3d = %.2f waves\n", name, a.numRegs, a.localSizeBytes, a.sharedSizeBytes, a.constSizeBytes,
        block, nb, warps, 100.0 * warps / max_warps, grid, nb > 0 ? (double) grid / ((double) nb * sms) : 0.0);
}

struct Stat { double med, mean, sd, lo, p10, p90, hi; };
Stat stat_of(std::vector<double> v) {
    Stat s{};
    if (v.empty()) return s;
    std::sort(v.begin(), v.end());
    const size_t n = v.size();
    auto q = [&](double f) { const double x = f * (n - 1); const size_t i = (size_t) x; const double r = x - i; return i + 1 < n ? v[i] * (1 - r) + v[i + 1] * r : v[i]; };
    double m = 0;
    for (double x : v) m += x;
    m /= n;
    double ss = 0;
    for (double x : v) ss += (x - m) * (x - m);
    s.med = q(0.5); s.mean = m; s.sd = n > 1 ? std::sqrt(ss / (n - 1)) : 0; s.lo = v.front(); s.p10 = q(0.1); s.p90 = q(0.9); s.hi = v.back();
    return s;
}
// the median of the paired per-round ratios b/a and its percentile-bootstrap 95 % interval (fixed seed)
void ratio_ci(const std::vector<double>& a, const std::vector<double>& b, double& med, double& lo, double& hi) {
    std::vector<double> r;
    for (size_t i = 0; i < a.size() && i < b.size(); ++i) r.push_back(b[i] / a[i]);
    med = stat_of(r).med;
    lo = hi = med;
    if (r.size() < 2) return;
    std::mt19937 g(1113);
    std::vector<double> meds;
    std::uniform_int_distribution<size_t> u(0, r.size() - 1);
    for (int k = 0; k < 2000; ++k) {
        std::vector<double> x(r.size());
        for (auto& y : x) y = r[u(g)];
        meds.push_back(stat_of(x).med);
    }
    std::sort(meds.begin(), meds.end());
    lo = meds[50];
    hi = meds[1949];
}

int run(int argc, char** argv) {
    const char* manifest = nullptr;
    const char* out_path = nullptr;
    int rounds = 100, rounds_part = 40;
    std::atexit(exit_guard);
    auto usage = [] { std::fprintf(stderr, "usage: x8_gputest --manifest x8_manifest.tsv --out RESULT.txt [--rounds 100] [--i-hold-the-lock]\n"); return kError; };
    for (int i = 1; i < argc; ++i) {
        const std::string a = argv[i];
        if (a == "--manifest" && i + 1 < argc) manifest = argv[++i];
        else if (a == "--out" && i + 1 < argc) out_path = argv[++i];
        else if (a == "--rounds" && i + 1 < argc) rounds = std::max(4, std::min(400, std::atoi(argv[++i])));
        else if (a == "--i-hold-the-lock") g_lock_override = true;   // the gap driver only
        else return usage();
    }
    if (!manifest || !out_path) return usage();
    {
        const int fd = open(out_path, O_WRONLY | O_CREAT | O_EXCL, 0644);   // never overwrite a result
        if (fd < 0) { std::fprintf(stderr, "x8_gputest: cannot create %s (exists?)\n", out_path); return kError; }
        g_out = fdopen(fd, "w");
    }
    const std::time_t now = std::time(nullptr);
    char ts[64];
    std::strftime(ts, sizeof ts, "%F %T %Z", std::localtime(&now));
    say("X8 GPU test (r24): the packed BF16 hyper-connection read vs the served GR_FORK read\n");
    say("started %s; build: %s\n", ts, X8_BUILD_ID);
    say("binary sha256 %s\n", sha256_self().c_str());
    say("manifest %s, result %s, rounds %d (+%d attribution)\n\n", manifest, out_path, rounds, rounds_part);

    // ---- preflight (the gap's lock, memory, NVML), then the inputs: nothing touches CUDA before they are all checked
    const std::string uuid = preflight();
    Inputs in = read_manifest(manifest);
    if (fsize(in.gguf) != in.gguf_size) die(kError, "the GGUF %s is not the manifest's (%lld B)", in.gguf.c_str(), in.gguf_size);
    if (fsize(in.pack) != in.pack_size) die(kError, "the pack %s is not the manifest's (%lld B)", in.pack.c_str(), in.pack_size);
    size_t orig_bytes = 0, norm_bytes = 0;
    int n_bf = 0, n_norm = 0;
    for (auto& t : in.t) {
        if (t.packed) { t.dev = orig_bytes; orig_bytes += (size_t) (t.bytes + 255) / 256 * 256; ++n_bf; }
        else { t.dev = norm_bytes; norm_bytes += (size_t) (t.bytes + 255) / 256 * 256; ++n_norm; }
    }
    if (n_bf != 290 || n_norm != 97) die(kError, "manifest: %d packed / %d norm tensors (expected 290 / 97)", n_bf, n_norm);
    // the inputs are held in host memory (2.3 GB) until they are uploaded: they must fit above the floor
    const unsigned long long host_need = (unsigned long long) in.pack_size + orig_bytes + norm_bytes;
    {
        const long long ma = memavail_kb();
        if ((unsigned long long) ma * 1024ull < (unsigned long long) kFloorKB * 1024ull + host_need + (512ull << 20))
            die(kRefused, "MemAvailable %lld MiB < the 12 GiB floor + %llu MiB of inputs + 512 MiB", ma / 1024, host_need >> 20);
    }
    std::vector<uint8_t> h_pack((size_t) in.pack_size), h_orig(orig_bytes), h_norm(norm_bytes);
    std::string pack_hx;
    const double t_load = secs();
    {
        const int fg = open(in.gguf.c_str(), O_RDONLY), fp = open(in.pack.c_str(), O_RDONLY);
        if (fg < 0 || fp < 0) die(kError, "cannot open the GGUF or the pack");
        EVP_MD_CTX* sh = EVP_MD_CTX_new();
        EVP_DigestInit_ex(sh, EVP_sha256(), nullptr);
        std::vector<int> order(in.t.size());
        for (size_t i = 0; i < order.size(); ++i) order[i] = (int) i;
        long long pack_next = 0, crc_bad = 0;
        // the pack's regions in file order (one pass = the whole-file sha256), then the GGUF ranges in file order
        std::sort(order.begin(), order.end(), [&](int a, int b) { return in.t[a].pack_off < in.t[b].pack_off; });
        for (int i : order) {
            const Tensor& t = in.t[i];
            if (!t.packed) continue;
            if (t.pack_off != pack_next) die(kError, "pack regions are not contiguous at %s", t.name.c_str());
            uint8_t* dst = h_pack.data() + t.pack_off;
            read_into(fp, t.pack_off, t.pack_bytes, dst, "the pack");
            EVP_DigestUpdate(sh, dst, (size_t) t.pack_bytes);
            if ((uint32_t) crc32(0L, dst, (uInt) t.pack_bytes) != t.crc_pack) { ++crc_bad; say("CRC mismatch: pack region of %s\n", t.name.c_str()); }
            pack_next += t.pack_bytes;
        }
        if (pack_next != in.pack_size) die(kError, "pack regions cover %lld of %lld B", pack_next, in.pack_size);
        unsigned char md[32];
        unsigned ml = 0;
        EVP_DigestFinal_ex(sh, md, &ml);
        EVP_MD_CTX_free(sh);
        pack_hx = hex32(md);
        if (in.pack_sha != pack_hx) die(kError, "pack sha256 %s, manifest %s", pack_hx.c_str(), in.pack_sha.c_str());
        std::sort(order.begin(), order.end(), [&](int a, int b) { return in.t[a].gguf_off < in.t[b].gguf_off; });
        for (int i : order) {
            const Tensor& t = in.t[i];
            uint8_t* dst = (t.packed ? h_orig.data() : h_norm.data()) + t.dev;
            read_into(fg, t.gguf_off, t.bytes, dst, t.name.c_str());
            if ((uint32_t) crc32(0L, dst, (uInt) t.bytes) != t.crc_orig) { ++crc_bad; say("CRC mismatch: GGUF bytes of %s\n", t.name.c_str()); }
        }
        close(fg);
        close(fp);
        if (crc_bad) die(kError, "%lld CRC mismatches between the manifest and the files", crc_bad);
        say("inputs (before any CUDA call): pack %lld B, sha256 %.12s as the manifest; %d BF16 tensors (%zu B) + %d F32 norms "
            "from the GGUF; every CRC32 as the manifest; %.1f s\n", in.pack_size, pack_hx.c_str(), n_bf, orig_bytes, n_norm,
            secs() - t_load);
    }
    {
        const long long ma = memavail_kb();
        say("MemAvailable with the inputs in host memory: %lld MiB\n", ma / 1024);
        if (ma < kFloorKB) die(kRefused, "MemAvailable %lld MiB < 12 GiB after loading", ma / 1024);
    }

    // ---- CUDA: the 5080 only, the served form's env
    setenv("CUDA_VISIBLE_DEVICES", uuid.c_str(), 1);
    setenv("STRATA_GR_FORK", "1", 1);                  // the served form's HC read (configs/P028x.json env)
    for (const char* v : {"STRATA_HC_PERSIST", "STRATA_HC_Q8", "STRATA_HC_REQ8", "STRATA_QFUSE", "STRATA_GR_V3",
                          "STRATA_HC_SPLIT", "STRATA_GR_FAST", "CUDA_LAUNCH_BLOCKING"})
        unsetenv(v);
    int ndev = 0;
    CK(cudaGetDeviceCount(&ndev));
    if (ndev != 1) die(kError, "%d CUDA devices visible, expected the 5080 alone", ndev);
    CK(cudaSetDevice(0));
    cudaDeviceProp prop{};
    CK(cudaGetDeviceProperties(&prop, 0));
    if (std::strstr(prop.name, "RTX 5080") == nullptr || prop.major != 12 || prop.minor != 0)
        die(kError, "CUDA device 0 is %s (sm_%d%d), not the RTX 5080", prop.name, prop.major, prop.minor);
    if ((unsigned) prop.pciBusID != g_bus || (unsigned) prop.pciDomainID != g_domain)
        die(kError, "CUDA device 0 is at %04x:%02x, the 5080 at %04x:%02x", prop.pciDomainID, prop.pciBusID, g_domain, g_bus);
    int rt = 0, drv = 0;
    cudaRuntimeGetVersion(&rt);
    cudaDriverGetVersion(&drv);
    say("device: %s sm_%d%d, %d SMs, %d threads/SM, %d regs/SM, %zu B smem/SM, L2 %d MiB, bus %02x; runtime %d, driver %d\n",
        prop.name, prop.major, prop.minor, prop.multiProcessorCount, prop.maxThreadsPerMultiProcessor, prop.regsPerMultiprocessor,
        prop.sharedMemPerMultiprocessor, prop.l2CacheSize >> 20, prop.pciBusID, rt, drv);
    if (!sk::fused_gr_fork_enabled()) die(kError, "STRATA_GR_FORK did not take effect in the served object");
    const int sms = prop.multiProcessorCount, max_warps = prop.maxThreadsPerMultiProcessor / 32;
    // one pooled device allocation each for the pack, the BF16 originals and the norms
    uint8_t *d_pack = nullptr, *d_orig = nullptr, *d_norm = nullptr;
    CK(cudaMalloc(&d_pack, (size_t) in.pack_size));
    CK(cudaMalloc(&d_orig, orig_bytes));
    CK(cudaMalloc(&d_norm, norm_bytes));
    CK(cudaMemcpy(d_pack, h_pack.data(), h_pack.size(), cudaMemcpyHostToDevice));
    CK(cudaMemcpy(d_orig, h_orig.data(), h_orig.size(), cudaMemcpyHostToDevice));
    CK(cudaMemcpy(d_norm, h_norm.data(), h_norm.size(), cudaMemcpyHostToDevice));
    std::vector<uint8_t>().swap(h_pack);
    std::vector<uint8_t>().swap(h_orig);
    std::vector<uint8_t>().swap(h_norm);
    say("uploaded: the pack as one pooled allocation (%lld B), the originals (%zu B), the norms (%zu B)\n", in.pack_size,
        orig_bytes, norm_bytes);
    auto T_ = [&](const std::string& n) -> const Tensor& {
        auto it = in.by_name.find(n);
        if (it == in.by_name.end()) die(kError, "manifest: no %s", n.c_str());
        return in.t[it->second];
    };
    auto mat = [&](const Tensor& t) {
        x8::Mat P;
        P.sm = d_pack + t.sm; P.off = reinterpret_cast<const uint32_t*>(d_pack + t.off); P.hdr = d_pack + t.hdr;
        P.patch = d_pack + t.patch; P.idx = reinterpret_cast<const uint32_t*>(d_pack + t.idx);
        return P;
    };
    auto bf = [&](const Tensor& t) { return reinterpret_cast<const uint16_t*>(d_orig + t.dev); };
    std::vector<Shape> shapes;
    for (int l = 0; l < 48; ++l)
        for (int h = 0; h < 2; ++h) {
            const std::string p = "blk." + std::to_string(l) + (h == 0 ? ".hc_attn_" : ".hc_ffn_");
            const Tensor &d = T_(p + "down.weight"), &u = T_(p + "up.weight"), &ij = T_(p + "inject.weight"), &nm = T_(p + "norm.weight");
            if (d.ne0 != kD || d.ne1 != kLR || u.ne0 != kLR || u.ne1 != kD || ij.ne0 != kD || ij.ne1 != kHC || nm.ne0 != kD)
                die(kError, "unexpected shapes at %s", p.c_str());
            shapes.push_back(Shape{p, reinterpret_cast<const float*>(d_norm + nm.dev), bf(d), bf(u), bf(ij), mat(d), mat(u)});
        }
    {
        const Tensor &d = T_("output_hc_down.weight"), &u = T_("output_hc_up.weight"), &nm = T_("output_hc_norm.weight");
        shapes.push_back(Shape{"output_hc_", reinterpret_cast<const float*>(d_norm + nm.dev), bf(d), bf(u), nullptr, mat(d), mat(u)});
    }
    cudaStream_t st;
    CK(cudaStreamCreateWithFlags(&st, cudaStreamNonBlocking));
    bool pass = true;

    // ================================================================ (a) weight round trip
    say("\n(a) weight round trip on the GPU (the read's decoder and lane maps), every value of the 290 packed tensors\n");
    {
        std::vector<const Tensor*> list;
        for (const auto& t : in.t) if (t.packed) list.push_back(&t);
        x8::RtOut* d_rt = nullptr;
        CK(cudaMalloc(&d_rt, sizeof(x8::RtOut) * list.size()));
        std::vector<x8::RtOut> h(list.size(), x8::RtOut{0, 0, ~0ull});
        CK(cudaMemcpy(d_rt, h.data(), sizeof(x8::RtOut) * h.size(), cudaMemcpyHostToDevice));
        for (size_t i = 0; i < list.size(); ++i) {
            x8::roundtrip(mat(*list[i]), bf(*list[i]), list[i]->ne0, list[i]->ne1, d_rt + i, st);
            CK(cudaGetLastError());
        }
        CK(cudaStreamSynchronize(st));
        CK(cudaMemcpy(h.data(), d_rt, sizeof(x8::RtOut) * h.size(), cudaMemcpyDeviceToHost));
        std::map<std::string, std::array<unsigned long long, 5>> roles;   // tensors, values, differ, escapes met, escapes packed
        int bad_t = 0;
        for (size_t i = 0; i < list.size(); ++i) {
            const Tensor& t = *list[i];
            auto& r = roles[t.role];
            r[0] += 1; r[1] += (unsigned long long) t.ne0 * t.ne1; r[2] += h[i].bad; r[3] += h[i].esc; r[4] += (unsigned long long) t.n_esc;
            if (h[i].bad != 0 || h[i].esc != (unsigned long long) t.n_esc) {
                ++bad_t;
                if (bad_t <= 20) say("  MISMATCH %s: %llu values differ (first at value %llu), escapes met %llu of %lld\n", t.name.c_str(),
                                     h[i].bad, h[i].first, h[i].esc, t.n_esc);
            }
        }
        unsigned long long tv = 0, tb = 0, te = 0;
        for (const auto& [role, r] : roles) {
            say("  %-9s %3llu tensors, %11llu values: %llu differ; escapes met %llu of %llu\n", role.c_str(), r[0], r[1], r[2], r[3], r[4]);
            tv += r[1]; tb += r[2]; te += r[3];
        }
        const bool ok = bad_t == 0 && tv == 639631360ull;
        say("  (a) %s: %llu values compared bitwise, %llu differ, %llu escapes patched, %d tensors off\n", ok ? "PASS" : "FAIL", tv, tb, te, bad_t);
        pass &= ok;
        CK(cudaFree(d_rt));
    }

    // ================================================================ (b) output equality vs the served read
    say("\n(b) output equality: the served read (fused_gr_read_multi, STRATA_GR_FORK=1, linked object) vs the packed read, "
        "widths 1-8, %zu shapes (96 per-layer + the final mixer), pending write off/on, 2 activation seeds\n", shapes.size());
    {
        State A = make_state(), B = make_state();
        const int n_cases = 2 * 2 * (int) shapes.size() * kMaxT;
        unsigned long long* d_cnt = nullptr;
        CK(cudaMalloc(&d_cnt, sizeof(unsigned long long) * 3 * kRegions * n_cases));
        CK(cudaMemset(d_cnt, 0, sizeof(unsigned long long) * 3 * kRegions * n_cases));
        struct Case { int seed, apply, shape, T; };
        std::vector<Case> cases;
        sk::FusedGrArgs fa[kMaxT], fb[kMaxT];
        for (int seed = 1; seed <= 2; ++seed)
            for (int apply = 0; apply <= 1; ++apply)
                for (int s = 0; s < (int) shapes.size(); ++s)
                    for (int T = 1; T <= kMaxT; ++T) {
                        const int ci = (int) cases.size();
                        cases.push_back(Case{seed, apply, s, T});
                        const unsigned long long sd = (unsigned long long) ci * 7919ull + 17ull * seed;
                        CK(cudaMemsetAsync(A.base, 0, A.n_clear * sizeof(float), st));
                        CK(cudaMemsetAsync(B.base, 0, B.n_clear * sizeof(float), st));
                        fill_tokens<<<160, 256, 0, st>>>(A.R, B.R, T, kD, kD, sd * 3 + 0, -2.0f, 2.0f);
                        fill_tokens<<<80, 256, 0, st>>>(A.bo, B.bo, T, kN, kN, sd * 3 + 1, -2.0f, 1.0f);
                        fill_tokens<<<1, 64, 0, st>>>(A.injB, B.injB, T, kHC, kHC, sd * 3 + 2, -1.0f, 0.5f);
                        CK(cudaGetLastError());
                        make_args(fa, T, A, shapes[s], apply != 0, A.injB, A.injA);
                        make_args(fb, T, B, shapes[s], apply != 0, B.injB, B.injA);
                        sk::fused_gr_read_multi(fa, T, A.scr, st);                       // the served read
                        x8::read_multi(fb, T, shapes[s].pd, shapes[s].pu, B.scr, st);    // the packed read
                        CK(cudaGetLastError());
                        CmpArgs c{};
                        const float* ra[kRegions] = {A.R, A.injA, A.lo, A.rs, A.mixed};
                        const float* rb[kRegions] = {B.R, B.injA, B.lo, B.rs, B.mixed};
                        const long long rn[kRegions] = {(long long) T * kD, (long long) T * kHC, (long long) T * kLR, (long long) T * kHC, (long long) T * kN};
                        for (int r = 0; r < kRegions; ++r) {
                            c.a[r] = reinterpret_cast<const uint32_t*>(ra[r]);
                            c.b[r] = reinterpret_cast<const uint32_t*>(rb[r]);
                            c.n[r] = rn[r];
                        }
                        cmp_kernel<<<dim3(40, kRegions), 256, 0, st>>>(c, d_cnt + (size_t) ci * 3 * kRegions);
                        CK(cudaGetLastError());
                    }
        CK(cudaStreamSynchronize(st));
        std::vector<unsigned long long> cnt((size_t) 3 * kRegions * n_cases);
        CK(cudaMemcpy(cnt.data(), d_cnt, cnt.size() * sizeof(unsigned long long), cudaMemcpyDeviceToHost));
        const char* rname[kRegions] = {"R_out", "inject_out", "lo", "rs", "mixed"};
        unsigned long long tot_bad = 0, tot_nonfin = 0, tot_floats = 0;
        int bad_cases = 0;
        // non-trivial = in every case of the (width, shape) pair: no non-finite float in any served output, and lo and
        // mixed each hold a non-zero float (else the comparison would be vacuous there)
        const int n_shapes = (int) shapes.size(), n_pairs = kMaxT * n_shapes;
        std::vector<char> pair_ok((size_t) n_pairs, 1);
        double min_lo_frac = 1.0, min_mixed_frac = 1.0;
        unsigned long long per_T_bad[kMaxT + 1] = {0}, per_T_cases[kMaxT + 1] = {0}, per_T_floats[kMaxT + 1] = {0};
        for (int ci = 0; ci < n_cases; ++ci) {
            const Case& k = cases[ci];
            unsigned long long b = 0, nf = 0;
            for (int r = 0; r < kRegions; ++r) {
                const unsigned long long* p = cnt.data() + (size_t) ci * 3 * kRegions + 3 * r;
                b += p[0];
                nf += p[1];
            }
            tot_nonfin += nf;
            const unsigned long long lo_nz = cnt[(size_t) ci * 3 * kRegions + 3 * 2 + 2], mx_nz = cnt[(size_t) ci * 3 * kRegions + 3 * 4 + 2];
            min_lo_frac = std::min(min_lo_frac, (double) lo_nz / ((double) k.T * kLR));
            min_mixed_frac = std::min(min_mixed_frac, (double) mx_nz / ((double) k.T * kN));
            if (nf != 0 || lo_nz == 0 || mx_nz == 0) pair_ok[(size_t) (k.T - 1) * n_shapes + k.shape] = 0;
            const long long fl = (long long) k.T * (kD + kHC + kLR + kHC + kN);
            tot_floats += fl;
            per_T_floats[k.T] += fl;
            per_T_cases[k.T] += 1;
            per_T_bad[k.T] += b;
            tot_bad += b;
            if (b) {
                ++bad_cases;
                if (bad_cases <= 20) {
                    std::string w;
                    for (int r = 0; r < kRegions; ++r) {
                        const unsigned long long x = cnt[(size_t) ci * 3 * kRegions + 3 * r];
                        if (x) w += std::string(" ") + rname[r] + "=" + std::to_string(x);
                    }
                    say("  MISMATCH seed %d apply %d %s T=%d:%s\n", k.seed, k.apply, shapes[k.shape].name.c_str(), k.T, w.c_str());
                }
            }
        }
        for (int T = 1; T <= kMaxT; ++T)
            say("  T=%d: %3llu cases, %10llu output floats compared, %llu differ\n", T, per_T_cases[T], per_T_floats[T], per_T_bad[T]);
        int pairs_ok = 0, shown = 0;
        for (int q = 0; q < n_pairs; ++q) {
            if (pair_ok[(size_t) q]) { ++pairs_ok; continue; }
            if (++shown <= 20) say("  TRIVIAL or non-finite served output: T=%d %s\n", q / n_shapes + 1, shapes[q % n_shapes].name.c_str());
        }
        const bool sane = pairs_ok == n_pairs;
        const bool ok = tot_bad == 0 && bad_cases == 0 && sane;
        say("  non-trivial served outputs in %d of %d (width, shape) pairs (each pair's 4 cases: no non-finite float, lo and mixed "
            "non-zero); smallest non-zero share in a case: lo %.4f, mixed %.4f; non-finite floats in all %llu\n", pairs_ok, n_pairs,
            min_lo_frac, min_mixed_frac, tot_nonfin);
        say("  (b) %s: %d cases, %llu output floats compared bitwise, %llu differ in %d cases; non-trivial in %d of %d pairs\n",
            ok ? "PASS" : "FAIL", n_cases, tot_floats, tot_bad, bad_cases, pairs_ok, n_pairs);
        pass &= ok;
        std::vector<uint32_t> sa(sk::kGrForkScratchFloats), sb(sk::kGrForkScratchFloats);
        CK(cudaMemcpy(sa.data(), A.scr, sa.size() * 4, cudaMemcpyDeviceToHost));
        CK(cudaMemcpy(sb.data(), B.scr, sb.size() * 4, cudaMemcpyDeviceToHost));
        size_t sdiff = 0;
        for (size_t i = 0; i < sa.size(); ++i) sdiff += sa[i] != sb[i];
        say("  info: the two fork scratches after %d reads each: %zu of %zu floats differ; counters %u %u %u %u / %u %u %u %u\n",
            n_cases, sdiff, sa.size(), sa[0], sa[1], sa[2], sa[3], sb[0], sb[1], sb[2], sb[3]);
        CK(cudaFree(d_cnt));
        CK(cudaFree(A.base));
        CK(cudaFree(B.base));
    }

    // ================================================================ (c) timing
    say("\n(c) timing: one window's 96 per-layer reads (pending write on, inject ping-pong as verify.cpp) as one CUDA graph per "
        "read and width; %d interleaved rounds (order alternates, widths rotate); per read = graph time / 96\n", rounds);
    enum Kind { kFull = 0, kDownOnly = 1, kUpOnly = 2 };
    State TS[2][kMaxT + 1];
    for (int T = 1; T <= kMaxT; ++T)
        for (int im = 0; im < 2; ++im) TS[im][T] = make_state();
    for (int T = 1; T <= kMaxT; ++T) {   // the same start state for both reads
        const unsigned long long sd = 100000ull + T;
        fill_tokens<<<160, 256, 0, st>>>(TS[0][T].R, TS[1][T].R, T, kD, kD, sd * 3, -1.0f, 1.0f);
        fill_tokens<<<80, 256, 0, st>>>(TS[0][T].bo, TS[1][T].bo, T, kN, kN, sd * 3 + 1, -1.0f, 0.0f);
        fill_tokens<<<1, 64, 0, st>>>(TS[0][T].injB, TS[1][T].injB, T, kHC, kHC, sd * 3 + 2, -1.0f, 0.0f);
    }
    CK(cudaStreamSynchronize(st));
    cudaStream_t cap;
    CK(cudaStreamCreateWithFlags(&cap, cudaStreamNonBlocking));
    auto one_read = [&](int im, int T, int s, State& S) {
        return std::function<void(cudaStream_t)>([&shapes, im, T, s, &S](cudaStream_t c) {
            sk::FusedGrArgs fa[kMaxT];
            const bool attn = s % 2 == 0;   // verify.cpp: the attention half reads inj2 -> inj, the FFN half inj -> inj2
            make_args(fa, T, S, shapes[s], true, attn ? S.injB : S.injA, attn ? S.injA : S.injB);
            if (im == 0) sk::fused_gr_read_multi(fa, T, S.scr, c);
            else x8::read_multi(fa, T, shapes[s].pd, shapes[s].pu, S.scr, c);
        });
    };
    cudaGraphExec_t ge[3][2][kMaxT + 1] = {};
    const void* hdown[2][5] = {};   // kernel handles from the captured launches: [read][tt]
    const void* hup[2][kMaxT + 1] = {};
    for (int im = 0; im < 2; ++im)
        for (int T = 1; T <= kMaxT; ++T) {
            State& S = TS[im][T];
            {   // the full read: the 96 reads captured as they are issued
                cudaGraph_t g;
                CK(cudaStreamBeginCapture(cap, cudaStreamCaptureModeRelaxed));
                for (int s = 0; s < kReads; ++s) one_read(im, T, s, S)(cap);
                CK(cudaStreamEndCapture(cap, &g));
                CK(cudaGraphInstantiate(&ge[kFull][im][T], g, 0));
                CK(cudaGraphDestroy(g));
            }
            // attribution: the same launches (captured per read), down ones only / up ones only, chained in order
            cudaGraph_t gd, gu;
            CK(cudaGraphCreate(&gd, 0));
            CK(cudaGraphCreate(&gu, 0));
            cudaGraphNode_t pd = nullptr, pu = nullptr;
            for (int s = 0; s < kReads; ++s) {
                std::vector<cudaGraph_t> keep;
                const auto L = capture_read(one_read(im, T, s, S), cap, keep);
                const int n_down = (int) std::count_if(L.begin(), L.end(), [](const Launch& l) { return l.down; });
                if (n_down != (T + 3) / 4 || (int) L.size() != n_down + 1) die(kError, "read %d at T=%d made %zu launches", s, T, L.size());
                for (const Launch& l : L) {
                    cudaGraphNode_t nn;
                    cudaGraphNode_t& prev = l.down ? pd : pu;
                    CK(cudaGraphAddKernelNode(&nn, l.down ? gd : gu, prev ? &prev : nullptr, prev ? 1 : 0, &l.p));
                    prev = nn;
                    if (s == 0) {
                        if (l.down) hdown[im][std::min(4, T - l.t0)] = l.p.func;
                        else hup[im][T] = l.p.func;
                    }
                }
                for (auto g : keep) CK(cudaGraphDestroy(g));
            }
            CK(cudaGraphInstantiate(&ge[kDownOnly][im][T], gd, 0));
            CK(cudaGraphInstantiate(&ge[kUpOnly][im][T], gu, 0));
            CK(cudaGraphDestroy(gd));
            CK(cudaGraphDestroy(gu));
        }
    cudaEvent_t ev[2 * 2 * kMaxT];
    for (auto& e : ev) CK(cudaEventCreate(&e));
    std::vector<double> ms[3][2][kMaxT + 1];
    auto time_kind = [&](int kind, int R, int warm) {
        for (int w = 0; w < warm; ++w)
            for (int T = 1; T <= kMaxT; ++T)
                for (int im = 0; im < 2; ++im) CK(cudaGraphLaunch(ge[kind][im][T], st));
        CK(cudaStreamSynchronize(st));
        for (int r = 0; r < R; ++r) {
            int k = 0;
            int idx[2 * kMaxT][2];
            for (int ti = 0; ti < kMaxT; ++ti) {
                const int T = 1 + (ti + r) % kMaxT;
                for (int o = 0; o < 2; ++o) {
                    const int im = ((r + ti) % 2 == 0) ? o : 1 - o;
                    CK(cudaEventRecord(ev[2 * k], st));
                    CK(cudaGraphLaunch(ge[kind][im][T], st));
                    CK(cudaEventRecord(ev[2 * k + 1], st));
                    idx[k][0] = im;
                    idx[k][1] = T;
                    ++k;
                }
            }
            CK(cudaStreamSynchronize(st));
            for (int q = 0; q < k; ++q) {
                float e = 0;
                CK(cudaEventElapsedTime(&e, ev[2 * q], ev[2 * q + 1]));
                ms[kind][idx[q][0]][idx[q][1]].push_back(e);
            }
        }
    };
    // (the capture above only records launches; nothing ran, so both chains start from the filled state)
    say("  GPU before: %s\n", gpu_state().c_str());
    const double t_time = secs();
    time_kind(kFull, rounds, 3);
    say("  GPU after the full-read rounds: %s (%.1f s)\n", gpu_state().c_str(), secs() - t_time);
    bool chain_ok = true;   // both reads ran the same graphs the same number of times from the same start state
    {
        std::vector<uint32_t> a, b;
        for (int T = 1; T <= kMaxT; ++T) {
            const size_t n = TS[0][T].n_clear;
            a.resize(n);
            b.resize(n);
            CK(cudaMemcpy(a.data(), TS[0][T].base, n * 4, cudaMemcpyDeviceToHost));
            CK(cudaMemcpy(b.data(), TS[1][T].base, n * 4, cudaMemcpyDeviceToHost));
            size_t d = 0, nf = 0;
            for (size_t i = 0; i < n; ++i) { d += a[i] != b[i]; nf += (a[i] & 0x7F800000u) == 0x7F800000u; }
            if (d || nf) chain_ok = false;
            say("  chain T=%d: %d x 96 chained reads each; %zu of %zu state floats differ, %zu non-finite\n", T, rounds + 3, d, n, nf);
        }
    }
    say("  chained-state equality inside the timed graphs: %s\n", chain_ok ? "PASS" : "FAIL");
    pass &= chain_ok;
    time_kind(kDownOnly, rounds_part, 2);
    time_kind(kUpOnly, rounds_part, 2);
    say("  GPU after the attribution rounds: %s (%.1f s of timing)\n", gpu_state().c_str(), secs() - t_time);
    const char* kname[3] = {"full read (down + up), the served dispatch", "down launches only", "up launches only"};
    for (int kind = 0; kind < 3; ++kind) {
        say("\n  %s: us per read - median [p10, p90], mean +- sd, min - over %zu rounds; ratio = packed / served paired by round, "
            "median [95 %% bootstrap]; saved = 96 x (served - packed) median\n", kname[kind], ms[kind][0][1].size());
        say("   T |  served (GR_FORK)                             |  packed (x8)                                  | ratio                    | saved per window\n");
        for (int T = 1; T <= kMaxT; ++T) {
            const Stat a = stat_of(ms[kind][0][T]), b = stat_of(ms[kind][1][T]);
            double rm, rl, rh;
            ratio_ci(ms[kind][0][T], ms[kind][1][T], rm, rl, rh);
            const double k = 1000.0 / kReads;
            say("   %d | %7.2f [%7.2f, %7.2f] %7.2f+-%5.2f %7.2f | %7.2f [%7.2f, %7.2f] %7.2f+-%5.2f %7.2f | %.4f [%.4f, %.4f] | %+8.1f us\n",
                T, a.med * k, a.p10 * k, a.p90 * k, a.mean * k, a.sd * k, a.lo * k, b.med * k, b.p10 * k, b.p90 * k, b.mean * k,
                b.sd * k, b.lo * k, rm, rl, rh, (a.med - b.med) * 1000.0);
        }
    }
    // machine-readable summary, one line per (kind, width) and one combined line per kind:
    //   X8 TIMING kind=full|down|up T=<1..8> rounds=N served_us_med= served_us_mean= packed_us_med= packed_us_mean=
    //             ratio_med= ratio_ci95_lo= ratio_ci95_hi=         (us per read; ratio = packed / served paired by round)
    //   X8 TIMING kind=... T=1-8 weights=equal ...                 (per round: sum over the 8 widths of packed / of served)
    say("\n");
    for (int kind = 0; kind < 3; ++kind) {
        const char* kn = kind == kFull ? "full" : kind == kDownOnly ? "down" : "up";
        const double k = 1000.0 / kReads;
        double sm_mean = 0, pk_mean = 0;
        std::vector<double> sum_s(ms[kind][0][1].size(), 0.0), sum_p(ms[kind][0][1].size(), 0.0);
        for (int T = 1; T <= kMaxT; ++T) {
            const Stat a = stat_of(ms[kind][0][T]), b = stat_of(ms[kind][1][T]);
            double rm, rl, rh;
            ratio_ci(ms[kind][0][T], ms[kind][1][T], rm, rl, rh);
            say("X8 TIMING kind=%s T=%d rounds=%zu served_us_med=%.3f served_us_mean=%.3f packed_us_med=%.3f packed_us_mean=%.3f "
                "ratio_med=%.4f ratio_ci95_lo=%.4f ratio_ci95_hi=%.4f\n", kn, T, ms[kind][0][T].size(), a.med * k, a.mean * k,
                b.med * k, b.mean * k, rm, rl, rh);
            sm_mean += a.mean * k / kMaxT;
            pk_mean += b.mean * k / kMaxT;
            for (size_t r = 0; r < sum_s.size() && r < ms[kind][0][T].size() && r < ms[kind][1][T].size(); ++r) {
                sum_s[r] += ms[kind][0][T][r];
                sum_p[r] += ms[kind][1][T][r];
            }
        }
        double rm, rl, rh;
        ratio_ci(sum_s, sum_p, rm, rl, rh);
        say("X8 TIMING kind=%s T=1-8 weights=equal rounds=%zu served_us_mean=%.3f packed_us_mean=%.3f ratio_med=%.4f "
            "ratio_ci95_lo=%.4f ratio_ci95_hi=%.4f\n", kn, sum_s.size(), sm_mean, pk_mean, rm, rl, rh);
    }
    {
        const Tensor &d = T_("blk.0.hc_attn_down.weight"), &u = T_("blk.0.hc_attn_up.weight"), &ij = T_("blk.0.hc_attn_inject.weight");
        say("\n  weight bytes a read (blk.0 attention): served %lld (down %lld + up %lld + inject %lld); packed %lld (down planes %lld "
            "+ up planes %lld, headers / patches / index / padding included, + the BF16 inject)\n", d.bytes + u.bytes + ij.bytes,
            d.bytes, u.bytes, ij.bytes, d.pack_bytes + u.pack_bytes + ij.bytes, d.pack_bytes, u.pack_bytes);
        say("  (at T > 4 both reads run the down launch twice; the second one re-reads the matrix mostly from L2)\n");
    }

    // ================================================================ kernel resources
    say("\nkernel resources (cudaFuncGetAttributes + cudaOccupancyMaxActiveBlocksPerMultiprocessor on the captured launches' "
        "own kernel handles; %d SMs, %d warps/SM)\n", sms, max_warps);
    {
        char nm[64];
        for (int im = 0; im < 2; ++im) {
            for (int tt = 1; tt <= 4; ++tt) {
                std::snprintf(nm, sizeof nm, "%s down<%d>", im == 0 ? "fork" : "x8", tt);
                attr(nm, hdown[im][tt], im == 1 ? x8::down_fn(tt) : nullptr, kDownThreads, kDownGrid, sms, max_warps);
            }
            for (int T = 1; T <= kMaxT; ++T) {
                std::snprintf(nm, sizeof nm, "%s up<%d>", im == 0 ? "fork" : "x8", T);
                attr(nm, hup[im][T], im == 1 ? x8::up_fn(T) : nullptr, kUpThreads, kUpGrid, sms, max_warps);
            }
        }
        say("  scratch: both reads use the fork's own %lld-float scratch and nothing else (no BF16 rebuild buffer)\n",
            (long long) sk::kGrForkScratchFloats);
    }
    for (auto& e : ev) CK(cudaEventDestroy(e));
    say("\nrun time %.1f s\n", secs());
    say("X8 EQUALITY - (a) weight round trip, (b) outputs at widths 1-8 on all 97 shapes, chained timed graphs: %s\n", pass ? "PASS" : "FAIL");
    result_line(pass ? kPass : kFail, "the timing is information for the X8 grade");
    std::fclose(g_out);
    g_out = nullptr;
    return pass ? kPass : kFail;
}
}  // namespace x8t

int main(int argc, char** argv) { return x8t::run(argc, argv); }
