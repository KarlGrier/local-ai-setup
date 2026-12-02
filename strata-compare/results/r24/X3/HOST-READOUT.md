# X3 host mapping read-out (read-only, 2026-11-13 10:42, kernel 7.0.0-43-generic, user karl, no sudo)

Grades used: **read** = read here; **not readable here** = exists but needs root or a capability this user lacks;
**not loaded / unsupported** = the kernel or hardware does not offer it as configured. Nothing was changed. The engine
was not running at read time (8080 idle-stopped), so link speeds below are idle values.

GPUs (/proc/driver/nvidia/gpus/*/information): RTX 5080 = 0000:01:00.0, RTX 4060 Ti = 0000:10:00.0. One NUMA node
(node0 = CPUs 0-31), numa_balancing 0.

## 1. IOMMU mode: read

`journalctl -k -b -o short-monotonic` (readable: user is in group adm; `dmesg` itself is refused, dmesg_restrict=1):

```
[0.155947] AMD-Vi: Using global IVHD EFR:0x246577efa2254afa, EFR2:0x0
[0.475247] iommu: Default domain type: Translated
[0.475247] iommu: DMA domain TLB invalidation policy: lazy mode
[0.521880] AMD-Vi: Interrupt remapping enabled
[0.608803] perf/amd_iommu: Detected AMD IOMMU #0 (2 banks, 4 counters/bank).
```

Kernel command line: `BOOT_IMAGE=... ro quiet splash vt.handoff=7` (no iommu= / amd_iommu= / pci= options).
/sys/class/iommu: `ivhd0`; /sys/kernel/iommu_groups: 36 groups.

Per GPU (the default domain line alone does not prove each device's DMA mapping; these do, at read time):

| GPU | BDF | iommu_group | /sys/bus/pci/devices/BDF/iommu_group/type |
|---|---|---|---|
| RTX 5080 | 0000:01:00.0 | 13 | `DMA-FQ` |
| RTX 4060 Ti | 0000:10:00.0 | 21 | `DMA-FQ` |

So both GPUs' DMA (pinned-host reads over PCIe, the helper's copies) goes through IOMMU translation with the lazy
flush queue (DMA-FQ), not identity/passthrough. What this costs per transfer (IOTLB misses on the 46.8 GiB pinned
arena) is not measured here.

## 2. PCIe MaxPayload / MaxReadReq: not readable here

- `lspci -s 01:00.0 -vv` and `-s 10:00.0 -vv`: `Capabilities: <access denied>` (DevCtl/DevCap, where MPS and MRRS
  live, are in the capability list).
- sysfs `config` is mode 0644 but returns only the first 64 bytes to a non-root reader (`cat config | wc -c` = 64 for
  both GPUs); the PCIe capability starts at 0x40 (5080) / 0x60 (4060 Ti), past what is returned. Linux has no sysfs
  attribute for MPS/MRRS. **MaxPayload and MaxReadReq: not readable here** (needs root `lspci -vv` or setpci).
- What is readable (sysfs, idle at read time):

| device | role | current link | max link | upstream |
|---|---|---|---|---|
| 0000:01:00.0 RTX 5080 | main | 2.5 GT/s x16 (idle downclock) | 32.0 GT/s x16 (Gen5) | 0000:00:01.1 (CPU root port, max 32 GT/s x16) |
| 0000:10:00.0 RTX 4060 Ti | helper | 2.5 GT/s x4 (idle) | 16.0 GT/s x8 (card) | 0000:0b:08.0, AMD 600 Series Chipset switch downstream port, max 16 GT/s x4 |

  Helper path: 00:02.1 (root port) -> 03:00.0 / 04:08.0 (first 600-series chipset switch) -> 0a:00.0 / 0b:08.0
  (second, daisy-chained chipset switch) -> 10:00.0. The slot is x4, so the 4060 Ti runs x4 at best (Gen4 x4).
- BARs (`lspci -v`, readable): 5080 prefetchable 16 GB, 4060 Ti prefetchable 8 GB, i.e. resizable BAR is in effect on
  both.

## 3. Hugepages: read

```
/proc/meminfo: AnonHugePages 0 kB, ShmemHugePages 0 kB, FileHugePages 215040 kB, HugePages_Total 0, HugePages_Free 0,
               HugePages_Rsvd 0, HugePages_Surp 0, Hugepagesize 2048 kB, Hugetlb 0 kB   (engine not running)
/sys/kernel/mm/hugepages: hugepages-2048kB nr=0 free=0 resv=0 surplus=0 overcommit=0; hugepages-1048576kB nr=0 (all 0)
/proc/sys/vm/nr_hugepages 0; hugetlb_shm_group 0; hugetlbfs mounted at /dev/hugepages (pagesize=2M), empty pool
THP enabled: always [madvise] never; defrag: always defer defer+madvise [madvise] never; shmem_enabled: [never]
THP per size: hugepages-2048kB [inherit] (= madvise); every other mTHP size (8K-1M) [never]
khugepaged: defrag 1, pages_to_scan 4096, scan_sleep_millisecs 10000, max_ptes_none 511
```

The served engine's arena line (logs/engine-P028x.log, last start): `expert arena: cudaHostRegister PORTABLE ok;
MAP_HUGETLB unavailable (needed 23983 2 MiB pages, vm.nr_hugepages=0); transparent huge pages requested
(MADV_HUGEPAGE)`. Source (strata-r23afetch src/core/pinned.cu:262-316): with THP=madvise the arena asks for
MADV_HUGEPAGE only when at least half of it could come from currently free 2 MiB blocks (else it says "NOT requested",
#2126); how much of the arena THP actually backs at run time is not logged (AnonHugePages of the engine would show
it). Reserved hugetlb pages: none (would need root: vm.nr_hugepages).

## 4. AMD uncore perf counters (amd_umc / amd_df / amd_l3): not loaded here; usable only as root

- `/sys/bus/event_source/devices/`: `amd_iommu_0 breakpoint cpu ibs_fetch ibs_op kprobe msr power power_core
  software tracepoint uprobe`. **No amd_umc, amd_df or amd_l3 PMU is registered.**
- Kernel: `CONFIG_PERF_EVENTS_AMD_UNCORE=m`; module on disk `/lib/modules/7.0.0-43-generic/kernel/arch/x86/events/amd/
  amd-uncore.ko.zst` ("AMD Uncore Driver", parm update_interval); **not loaded** (no entry in /proc/modules, no
  /sys/module/amd_uncore). Loading it needs root (modprobe), not done. Whether it registers amd_umc on this Zen 5 part
  is therefore unproven here (not "unsupported"; untested).
- `perf` 7.0.14 is installed; `perf list` knows this CPU's UMC metric definitions (`umc_mem_read_bandwidth`,
  `umc_mem_write_bandwidth`, `umc_mem_bandwidth`, `umc_data_bus_utilization`, `umc_cas_cmd_rate`, ...), which need the
  amd_umc PMU above.
- `/proc/sys/kernel/perf_event_paranoid` = 4 (Ubuntu: no perf_event_open for unprivileged users at all); `perf stat -e
  cycles true` as this user: "No supported events found. Access to performance monitoring and observability operations
  is limited." Uncore/UMC counting is system-wide anyway, so it needs root or CAP_PERFMON even once the module is loaded.
  Kernel lockdown is `[integrity]` (does not block perf).
- Present now: `power/energy-pkg` (RAPL package energy) and `amd_iommu_0` (2 banks x 4 counters), both also behind
  paranoid 4 for this user.
- Sampling interval: none to report here (nothing countable). For X5/X9: `perf stat -I` is a milliseconds interval, so
  even with the PMU loaded it cannot resolve ~190 us layer intervals; anything at that scale is a "candidate
  low-traffic interval", not proven idle RAM.

## Summary

| item | result |
|---|---|
| IOMMU default domain | Translated, lazy TLB invalidation (read) |
| IOMMU per GPU | both GPUs' groups `DMA-FQ` (translated, flush queue) (read) |
| MaxPayload / MaxReadReq | not readable here (lspci capabilities access denied; config 64 bytes only) |
| link capability | 5080 Gen5 x16 off the CPU; 4060 Ti Gen4 x4 behind two chained chipset switches (read; idle 2.5 GT/s at read time) |
| hugetlb | 0 pages reserved; hugetlbfs mounted, empty (read) |
| THP | madvise / defrag madvise; the arena requests MADV_HUGEPAGE conditionally (read) |
| amd_umc / amd_df / amd_l3 | not loaded (module present, root needed); perf blocked for this user (paranoid 4) |
