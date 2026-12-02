// X14 build-time test: the P/E classification and the CPU configs on simulated topologies (an i7-14700 under native
// Linux, the same under WSL, one with an untyped CPU, and a 16-core non-hybrid CPU). No timing, no fixture.
#define X14_NO_MAIN
#include "x14bench.cpp"
namespace {
Topo i7(bool wsl, int untyped = -1) {
    Topo t;
    t.hybrid = true; t.wsl = wsl; t.vendor = "GenuineIntel"; t.family = 6; t.model = 0xB7;
    for (int c = 0; c < 8; ++c)
        for (int h = 0; h < 2; ++h) {
            LCpu l; l.cpu = 2 * c + h; l.core = 8 * c; l.type = wsl ? 0 : 0x40; l.sys = wsl ? 0 : 1; l.cap = wsl ? -1 : 1024;
            t.cpus.push_back(l);
        }
    for (int e = 0; e < 12; ++e) {
        LCpu l; l.cpu = 16 + e; l.core = 64 + e; l.type = wsl ? 0 : 0x20; l.sys = wsl ? 0 : 2; l.cap = wsl ? -1 : 640;
        t.cpus.push_back(l);
    }
    if (untyped >= 0) t.cpus[(size_t) untyped].type = 0;
    for (auto& l : t.cpus) t.allowed.push_back(l.cpu);
    classify_topology(t);
    return t;
}
Topo zen16() {
    Topo t;
    t.hybrid = false; t.wsl = false; t.vendor = "AuthenticAMD";
    for (int c = 0; c < 32; ++c) { LCpu l; l.cpu = c; l.core = c % 16; t.cpus.push_back(l); t.allowed.push_back(c); }
    classify_topology(t);
    return t;
}
void show(const char* name, const Topo& t) {
    std::printf("== %s: pe_ok %d, %zu physical cores\n   P/E: %s\n", name, (int) t.pe_ok, t.cores.size(), t.pe_method.c_str());
    std::vector<Cfg> c = make_configs(t, {"P8", "C20", "P16s", "L28", "CALL"});
    for (auto& x : c) std::printf("   %-5s %s %s\n", x.name.c_str(), x.ok ? "ok " : "N/A", x.ok ? cpulist(x.cpus).c_str() : x.why.c_str());
}
}  // namespace
int main() {
    show("i7-14700, native Linux", i7(false));
    show("i7-14700, WSL", i7(true));
    show("i7-14700, native, CPU 5 untyped", i7(false, 5));
    show("16-core non-hybrid (this PC's shape)", zen16());
    return 0;
}
