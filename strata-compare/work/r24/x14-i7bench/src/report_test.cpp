// X14 build-time test of the report code on FAKE latencies (no timing): latency = job bytes / 20 GB/s * (1 + noise), so the
// weighted median single-expert job must come out near the weighted mean blob / 20 GB/s (~100 us) and every GB/s near 20.
#define X14_NO_MAIN
#include "x14bench.cpp"
int main() {
    Fixture fx = load_manifest("/home/USER/ai-speed-testing/strata-compare/work/r24/x14-i7bench");
    const Plan plan = make_plan(fx, 200, 100, 1113);
    double wsum = 0;
    for (auto& L : fx.layers) wsum += L.w;
    std::vector<double> wf(fx.fmt_names.size(), 0), wu(fx.fmt_names.size(), 0);
    for (auto& L : fx.layers) { wf[(size_t) L.fmt] += L.w / wsum; wu[(size_t) L.fmt] += 1.0 / 48; }
    std::mt19937 rng(1);
    std::uniform_real_distribution<double> ud(0.0, 0.1);
    std::vector<std::pair<Cfg, RunResult>> runs;
    Cfg c; c.name = "FAKE"; c.ok = true;
    RunResult r; r.cfg = "FAKE";
    for (auto& j : plan.timed) r.lat.push_back((double) j.bytes / 20e3 * (1.0 + ud(rng)));
    runs.push_back({c, r});
    report_config(fx, plan, runs[0].second, wf, wu);
    report_summary(fx, plan, runs, wf);
    double wb = 0;
    for (auto& L : fx.layers) wb += L.w / wsum * (double) L.blob;
    std::printf("\ncheck: weighted mean blob %.0f B -> %.1f us at 20 GB/s; with +0..10%% noise the median should be ~%.1f us\n", wb, wb / 20e3, wb / 20e3 * 1.05);
    std::vector<std::pair<double, double>> t = {{1, 1}, {2, 1}, {3, 2}};
    std::printf("wquantile({1:1,2:1,3:2}, 0.5) = %.0f (expect 2), 0.75 = %.0f (expect 3)\n", wquantile(t, 0.5), wquantile(t, 0.75));
    return 0;
}
