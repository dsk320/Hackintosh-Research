![Hackintosh Research · ThinkStation P360 and GeForce RTX 3080](macOS-NVIDIA-GPU-Lab/figures/p360.svg)

<p align="center">
  <a href="ThinkStation-P360-Hackintosh/"><img src="macOS-NVIDIA-GPU-Lab/figures/badge-cpu.svg" alt="Intel Core i9-12900K"></a>
  <a href="macOS-NVIDIA-GPU-Lab/"><img src="macOS-NVIDIA-GPU-Lab/figures/badge-gpu.svg" alt="GeForce RTX 3080"></a>
  <a href="UnrealEngine-NVIDIA-macOS/"><img src="macOS-NVIDIA-GPU-Lab/figures/badge-ue.svg" alt="Unreal Engine 5.7.4"></a>
  <a href="ThinkStation-P360-Hackintosh/display.md"><img src="macOS-NVIDIA-GPU-Lab/figures/badge-display.svg" alt="2560 × 1440 at 100 Hz"></a>
  <a href="ThinkStation-P360-Hackintosh/storage.md"><img src="macOS-NVIDIA-GPU-Lab/figures/badge-os.svg" alt="Intel macOS 15.8.4"></a>
</p>

**[中文](README.md) · English**　|　[Compatibility and known issues](COMPATIBILITY.en.md) · [Reproduce the tests](nvidia-macos-driver-nvk/REPRODUCE.en.md)

# Running macOS on a ThinkStation P360 with an RTX 3080

Why did enabling directional lighting bring Unreal Editor below 2 FPS? Why did the smaller of two images take 14 times as long to upload and copy? This archive follows both problems from the first visible symptom to a driver change, a repeatable test and an upstream pull request.

[GPU experiments](macOS-NVIDIA-GPU-Lab/) · [P360 hardware](ThinkStation-P360-Hackintosh/) · [Unreal Engine](UnrealEngine-NVIDIA-macOS/) · [Research timeline](macOS-NVIDIA-GPU-Lab/history.md) · [Patch index](nvidia-macos-driver-nvk/)

**P360 boot configuration**　[Download the identity-free EFI kit](https://github.com/dsk320/Hackintosh-Research/releases/tag/p360-oc109-r1) · [Setup and recovery](ThinkStation-P360-Hackintosh/OpenCore/README.en.md). Generate a private set of identifiers before testing on independent USB media.

## Performance on this workstation

<picture>
  <source media="(max-width: 1023px)" srcset="macOS-NVIDIA-GPU-Lab/figures/results-en-mobile.svg">
  <img width="100%" src="macOS-NVIDIA-GPU-Lab/figures/results-en.svg" alt="Unreal Editor averaged 1.76 FPS before the directional light fix and 92.075 FPS afterward. Median upload and copy time for a single BGRA8 image fell from 51.42 to 3.16 ms.">
</picture>

**Unreal Engine 5.7.4.** Several branches of a shader led to the same instruction, but the translator generated a large state machine for them. [Folding those branches](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/84) took the small Start level from **1.76 to 92.075 FPS** with deferred rendering, directional lighting and dynamic shadows enabled. The camera stayed fixed. Each baseline run lasted about five seconds. The patched run covered 5,525 frame intervals in 60 seconds. Larger projects need their own measurements. [Rendering notes](UnrealEngine-NVIDIA-macOS/rendering.md) · [Run summaries](UnrealEngine-NVIDIA-macOS/measurements.csv)

**Large image uploads.** The final 812 bytes of a 4267 × 2439 BGRA8 image fell outside the range the GPU could import as whole pages. The CPU copied the entire image. [Staging just the last row](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/92) cut the median upload and copy time from **51.42 to 3.16 ms**. The larger 4352 × 2448 control barely changed, from 3.67 to 3.66 ms. Each median covers 16 updates per build, excluding first frames. Timing starts at command encoding and ends at completion. [288-frame experiment](macOS-NVIDIA-GPU-Lab/upload/) · [Grouped results](macOS-NVIDIA-GPU-Lab/upload/summary.csv)

> **Did that fix the stutter in WeChat?** In all six RC25 trials, the system-wide driver counters still recorded a wait of at least 10 ms when a photo opened. The upload test used synthetic images in a separate process. The [comparison with Preview and Quick Look](macOS-NVIDIA-GPU-Lab/presentation.md) shows why window appearance, animation and GPU waits need separate measurements.

## Explore the research

The [40-item compatibility guide](COMPATIBILITY.en.md) and [reproduction guide](nvidia-macos-driver-nvk/REPRODUCE.en.md) are in English. Most of the detailed lab notes below are in Chinese.

| Question | Where to look |
| --- | --- |
| Where does the graphics driver spend time? | [Shader compilation](macOS-NVIDIA-GPU-Lab/compiler.md) · [Simulator and textures](macOS-NVIDIA-GPU-Lab/simulator/) · [Video decoding](macOS-NVIDIA-GPU-Lab/video/) · [Timing data](macOS-NVIDIA-GPU-Lab/data/) |
| What works on this P360? | [Front and rear USB ports](ThinkStation-P360-Hackintosh/usb.md) · [Dual boot, disks and Parallels Desktop 26](ThinkStation-P360-Hackintosh/storage.md) · [HiDPI and cursor positioning](ThinkStation-P360-Hackintosh/display.md) |
| Why might Unreal Editor fail to launch or render slowly? | [Intel startup crashes](UnrealEngine-NVIDIA-macOS/startup.md) · [Lighting and texture bindings](UnrealEngine-NVIDIA-macOS/rendering.md) · [MCP and automation](UnrealEngine-NVIDIA-macOS/mcp.md) |
| Which changes went upstream? | [Driver fork](https://github.com/dsk320/nvidia-macos-driver-nvk) · [11 pull requests and commit IDs](nvidia-macos-driver-nvk/reviews.csv) · [Separate checks for #90 and #92](nvidia-macos-driver-nvk/host-20261228.md) |

## Research timeline

The December 2026 timeline uses RC numbers for local experiments. Some candidates ran only in isolated tests. The [patch index](nvidia-macos-driver-nvk/) maps each fix to its upstream project and distinguishes the five changes that HighDelay merged in December from the six later submissions.

<picture>
  <source media="(max-width: 1023px)" srcset="macOS-NVIDIA-GPU-Lab/figures/timeline-en-mobile.svg">
  <img width="100%" src="macOS-NVIDIA-GPU-Lab/figures/timeline-en.svg" alt="December 16–18, initial hardware tests. December 19, resource lifetimes. December 21, Simulator. December 22, desktop compositing. December 23–25, image previews. December 28, testing six patches together.">
</picture>

[Full RC2–RC25 history](macOS-NVIDIA-GPU-Lab/history.md) · [December 28 integration results](nvidia-macos-driver-nvk/integration-20261228.md)

<details>
<summary>Six milestones and what remains unresolved</summary>

| December | Findings |
| --- | --- |
| 16–18 | **Initial setup.** Metal, WebGL and virtual machine graphics needed separate tests. The HiDPI pointer looked right but missed clicks near the bottom right. The [viewport analysis](ThinkStation-P360-Hackintosh/display.md) traced the offset to applying the scale factor twice. |
| 19 | **RC3–9.** Tests checked whether a buffer could be released while GPU commands still used it. A separate investigation reproduced frame corruption during concurrent decoding and a resource leak after failed initialization in the [upstream video library](macOS-NVIDIA-GPU-Lab/video/). |
| 21 | **RC10–14.** For [one large shader](macOS-NVIDIA-GPU-Lab/simulator/), the combined cold compile time for the base pipeline and its 8×8×1 variant fell from 31.49 to 3.71 seconds (median of three runs). In [separate NIR tests](macOS-NVIDIA-GPU-Lab/compiler.md), long sequences of writes sped up while short sequences slowed down. The cause of Simulator’s black wallpaper remains uncertain. |
| 22 | **RC15–18.** Median readback time fell from 312.20 to 5.07 ms in [five trials](macOS-NVIDIA-GPU-Lab/history.md) with a 4352 × 2448 half-float image and 256 extra bytes per row. The result applies to that layout. |
| 23–25 | **RC19–25.** The investigation moved from shader translation and window resizing to image uploads. One early build combined several changes and measured 55.56 versus 2.28 ms. The chart uses repeated measurements of the [last-row fix in isolation](macOS-NVIDIA-GPU-Lab/upload/). |
| 28 | **Integration.** All 24 merge orders for four driver patches produced the same source tree. The GPU tests used the existing NVK library without rebuilding Mesa for the optional optimization in #93. In a separate build with both video fixes, [304 decoded frames](macOS-NVIDIA-GPU-Lab/video/pair-20261228.csv) matched the reference output. |

</details>

## Verify the measurements

From the repository root, run the [offline checks](verify.py) with Python 3.9 or later. You can check the archived results without installing a driver, initializing the fork submodule or granting administrator access.

```sh
python3 -B verify.py
```

To inspect individual comparisons, run any of these commands from the same directory.

```sh
python3 -B UnrealEngine-NVIDIA-macOS/frames.py --summary UnrealEngine-NVIDIA-macOS/measurements.csv
python3 -B macOS-NVIDIA-GPU-Lab/upload/verify.py
python3 -B macOS-NVIDIA-GPU-Lab/data/recalculate.py
python3 -B macOS-NVIDIA-GPU-Lab/simulator/verify.py
```

**What the checks establish.** The Unreal script checks whether counts, elapsed times and reported frame rates agree. The upload script recalculates medians from individual frames and compares pixel checksums across runs. The other scripts audit window timings, shader benchmarks and Simulator data. Follow the [reproduction guide](nvidia-macos-driver-nvk/REPRODUCE.en.md) to run experiments on compatible hardware.

**Test environment.** ThinkStation P360 Tower, Intel Core i9-12900K, GeForce RTX 3080, macOS 15.8.4 on x86_64 and HighDelay’s NVK fork. The primary display ran at 2560 × 1440 and 100 Hz. Some tests used a second monitor. Compare display topology, render size and cache state before comparing results. [Sleep and wake reliability](ThinkStation-P360-Hackintosh/) and [intermittent frame delays](macOS-NVIDIA-GPU-Lab/simulator/) remain open questions.

## Credits and scope

Maintained by [dsk320](https://github.com/dsk320) with Codex assistance for tools, analysis and writing. Thanks to [NullMoth](https://github.com/nullmoth/nvidia-macos-driver), [HighDelay](https://github.com/HighDelay/nvidia-macos-driver-nvk), [mickys](https://github.com/mickys/nvenc) and the original contributors. The linked projects retain their respective licenses.

This archive contains measurements, research notes and small test programs. The P360 kit includes a sanitized EFI template, tools and pinned dependencies. Personal device identities, system driver installers, Apple and Epic runtimes, raw crash logs, application caches and personal images are excluded. When reporting an issue, include the GPU model, OS version, display mode, steps to reproduce and summary measurements. Keep device identifiers, account information and private projects out of public reports.
