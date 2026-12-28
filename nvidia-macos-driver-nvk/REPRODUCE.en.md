# Reproducing four HighDelay driver experiments

[Research home](../README.en.md) · [中文](REPRODUCE.md) · [Compatibility checklist](../COMPATIBILITY.en.md) · [Pull request index](README.md) · [Integration results](integration-20261228.md)

On the same RTX 3080, uploading a 4267 × 2439 image once took about 14 times as long as uploading a larger 4352 × 2448 image. To check the numbers, you only need step 1. With an Intel Mac and a build environment, you can also verify the patches. Step 5 requires a GPU already working with HighDelay.

| Question | How far to go | Requirements |
| --- | --- | --- |
| Can I recalculate the frame rates, timings and validation results on the home page? | [1 · Offline checks](#1-check-the-published-measurements) | Python 3.9 or later, standard library only |
| Do all merge orders for the four PRs produce the same source tree? | [2 · Verify and export](#2-pin-the-source-revisions-and-check-merge-order) | Python and Git with `merge-tree --write-tree` support. We used Git 2.50.1. |
| Do the bounds checks and upstream host tests pass? | [3 · Host tests](#3-check-bounds-and-regressions-on-the-host) | Intel macOS, Xcode and Python 3.11 or later |
| Can I build the Metal plug-in and shader translation library? | [4 · Isolated build](#4-build-the-plug-in-and-translation-library-in-isolation) | Also requires macOS SDK 26.2, Rust 1.98.1 and Cargo 1.98.1 |
| Did the code I built actually process the intended pixels? | [5 · GPU checks](#5-check-writes-and-readback-on-a-real-gpu) | Also requires a working HighDelay installation, NVAccel, NVK and the AIR runtime |

**Scope.** This guide builds the two user-space components used in the December 28, 2026 integration tests. [RC2 through RC25](../macOS-NVIDIA-GPU-Lab/history.md) identify local experiments on this machine. They also covered other patches, configurations and ideas we ultimately dropped. The repository contains no complete RC25 installer. These steps require no administrator privileges and leave the EFI, kernel collections, system plug-ins and desktop processes unchanged.

**Verified on December 28, 2026.** The combined tree passed all 76 host checks, both rotation scripts and 20 Wine package tests. On the RTX 3080, the four probes passed all 22 cases. We checked the loaded paths for the plug-in, translator and NVK in each process. The optional Mesa optimization in #93 stayed off. [Comparison protocol and troubleshooting](#6-compare-revisions-and-report-results)

## 1. Check the published measurements

Clone the research repository into a new working directory. If you already have a copy, start at its root and record the current commit. You can leave the fork submodule uninitialized.

```sh
git clone https://github.com/dsk320/Hackintosh-Research.git
cd Hackintosh-Research
git rev-parse HEAD
python3 -B verify.py
```

You can also run these checks individually. Each command reads only the archived data.

```sh
python3 -B macOS-NVIDIA-GPU-Lab/upload/verify.py
python3 -B UnrealEngine-NVIDIA-macOS/frames.py --summary UnrealEngine-NVIDIA-macOS/measurements.csv
python3 -B macOS-NVIDIA-GPU-Lab/data/recalculate.py
python3 -B macOS-NVIDIA-GPU-Lab/simulator/verify.py
```

- The [large image upload experiment](../macOS-NVIDIA-GPU-Lab/upload/) includes raw timings for 288 frames. With just the last-row fix, median time per update of a single 4267 × 2439 image fell from 51.42 to 3.16 ms. Each build contributed 16 updates after excluding first frames. The control image went from 3.67 to 3.66 ms.
- The [Unreal Engine directional lighting experiment](../UnrealEngine-NVIDIA-macOS/rendering.md) includes a summary for each run. To check the average FPS, divide the number of frame intervals by elapsed time in seconds. After the fix, the 60-second run recorded 5,525 intervals, or about 92.075 FPS using the measured duration. You cannot reconstruct individual frames from these summaries.
- The [WeChat image preview experiment](../macOS-NVIDIA-GPU-Lab/presentation.md) uses system-wide counters and window timings. All six RC25 trials recorded a wait of at least 10 ms. That counter alone cannot attribute the delay to a particular function in WeChat or the driver.

## 2. Pin the source revisions and check merge order

Run the remaining steps in order in the same terminal. From the research repository root, enter `nvidia-macos-driver-nvk`. Check that each block succeeds before moving on. Keep the new directory referenced by `lab` until you finish.

```sh
cd nvidia-macos-driver-nvk
lab=$(mktemp -d)
printf '%s\n' "$lab"
git init --bare "$lab/driver.git"
git -C "$lab/driver.git" fetch --no-tags https://github.com/HighDelay/nvidia-macos-driver-nvk.git \
    refs/heads/main:refs/heads/main \
    refs/pull/90/head:refs/heads/p90 refs/pull/91/head:refs/heads/p91 \
    refs/pull/92/head:refs/heads/p92 refs/pull/93/head:refs/heads/p93
python3 -B merge_orders.py driver "$lab/driver.git" --export "$lab/src"
git -C "$lab/src" rev-parse 'HEAD^{tree}'
git -C "$lab/src" status --porcelain
```

Fetch the complete history. The merge script selects Git objects by the full commit IDs in [reviews.csv](reviews.csv). If you already have the required history, set up `lab` as above, then skip to the `python3` line and replace `"$lab/driver.git"` with your local repository path. This research repository pins the `fork` submodule to an earlier revision, `945ebefc`. The baseline for this experiment is `1dbd9aab`.

| Input | Pinned revision | What the experiment covers |
| --- | --- | --- |
| [HighDelay baseline](https://github.com/HighDelay/nvidia-macos-driver-nvk/tree/1dbd9aabf4a3f08a1ffc90e933be6bad471ecfdf) | `1dbd9aab` | Already includes the first round of [changes from #84–88](README.md) |
| [#90](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/90) | `666e2230` | Removes dead stores to local pointers in fragment shaders that sample textures. Compiled into the Rust translation library. |
| [#91](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/91) | `b19cf947` | Resolves sRGB storage views at compute dispatch. The tests vary the binding order. |
| [#92](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/92) | `3e665f62` | Stages only the last row when it extends beyond the whole pages available for import. The tests check bounds, padding and readback. |
| [#93](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/93) | `78f0045e` | Includes an optional patch and tests for long chains of NIR stores. It is off by default. See step 6. |

The script should report the following tree. The final `status` command should print nothing.

```text
driver: 24 orders, 64 prefixes, 15 subsets, 14 changed paths, tree c389b6846280c4a698c18628f4845d8fa38c71a1
```

The [merge script](merge_orders.py) stores intermediate results as temporary Git objects. It checks all 24 permutations of the four changes and compares the orders within each of the 15 nonempty subsets. The 64 prefixes count distinct ordered sequences leading to intermediate or final merges. The exported checkout has a detached HEAD, full parent history and no configured push remote. Use the Git tree ID to identify the file contents. Temporary commit IDs serve only to track the merges. Omit `--export` to check merge order alone.

## 3. Check bounds and regressions on the host

Check the toolchain first. We tested on Intel macOS 15.8.4 with Apple Clang 17 and Python 3.12.16. You can run these host checks without the target GPU. Review the downloaded code first. The commands below run it as your current user. Temporary directories keep files separate but provide no security sandbox.

```sh
uname -m
sw_vers -productVersion
xcrun --sdk macosx --show-sdk-version
xcrun clang --version
python3 --version
python3 -B "$lab/src/tools/test_surface_host_span.py"
```

The last command extracts the actual import functions and compiles a C test with AddressSanitizer and UndefinedBehaviorSanitizer. Expect two `PASS` lines covering the last row, memory bounds, and shared import and synchronization of both planes in NV12 and P010. The test uses synthetic inputs and requires no running window compositor.

Fetch the same [Vulkan headers](https://github.com/KhronosGroup/Vulkan-Headers/tree/c46850864f4661461b0f6cb9922c058ffea4915e) as the experiment. This first invocation of [host_replay.py](host_replay.py) checks only the revisions and test list.

```sh
git init "$lab/headers"
git -C "$lab/headers" fetch --depth=1 https://github.com/KhronosGroup/Vulkan-Headers.git \
    c46850864f4661461b0f6cb9922c058ffea4915e
git -C "$lab/headers" checkout --detach FETCH_HEAD
python3 -B host_replay.py combined "$lab/src" "$lab/headers"
```

Once you see `Combined tree matches`, explicitly run the host tests.

```sh
python3 -B host_replay.py combined "$lab/src" "$lab/headers" --run
```

The reference run **passed all 76 tests with no skips**. It also ran two display rotation scripts and 20 Wine provider package tests. The script checks that the source and header checkouts are clean and uses a temporary home directory, scratch space and compiler cache for the run. To check #90 or #92 individually, follow the [single-PR report](host-20261228.md) to obtain the corresponding GitHub merge commits. The four-patch checkout can only establish results for the combined tree.

## 4. Build the plug-in and translation library in isolation

[build_lab.sh](build_lab.sh) builds natively for x86_64. Check which toolchain your terminal uses. On the first run, fetch dependencies from the lockfile while online. Skip `cargo fetch` if your cache already contains the same dependencies.

```sh
rustc -Vv
cargo -V
cargo fetch --locked --target x86_64-apple-darwin \
    --manifest-path "$lab/src/translator/wrapper/Cargo.toml"
bash build_lab.sh "$lab/src" "$lab/headers/include" "$lab/build"
```

The script sets a minimum macOS deployment target of 15.0. It compiles the plug-in with `-O2` and `NVMTL_RELEASE=1` and builds the Rust wrapper with `cargo build --release --locked --offline`. The initial build also compiles SPIR-V Tools, which can take several minutes without printing anything. To limit parallel jobs, prefix the `bash` command with `CARGO_BUILD_JOBS=3`.

| Output | What to check |
| --- | --- |
| `build/compat.diff` | SDK 26.2 lacks the `supportsPlacementSparse` property declaration. The script removes only this item from the `@dynamic` list in a temporary build copy. The original checkout should remain clean. |
| `NVMTLDriver` | The Metal-to-Vulkan plug-in includes #91 and #92. Both touch `plugin/nvmtl_vk.c`. Rebuild the whole plug-in to include the updated pipeline structure. |
| `libnvmtl_translate.dylib` | This translation library includes #90. Keep it beside the plug-in so the tests do not pick up the system copy. |
| `build/target` | Cargo’s intermediate files. Give each revision a separate, new build directory when comparing two versions. |

```sh
bin="$lab/build/NVMTLDriver.bundle/Contents/MacOS"
cat "$lab/build/compat.diff"
file "$bin/NVMTLDriver" "$bin/libnvmtl_translate.dylib"
shasum -a 256 "$bin/NVMTLDriver" "$bin/libnvmtl_translate.dylib"
git -C "$lab/src" status --porcelain
```

Both binaries should be x86_64. The final command should print nothing. Use the hashes to confirm that the tests ran the files you built. Toolchains and build paths can change the binary contents. The `.bundle` directory contains only the components needed for testing. **Do not copy it into the system plug-in directory.**

### How the upstream release build differs

This guide uses pinned Vulkan headers, a temporary source copy adapted to the local SDK, and Rust 1.98.1. At the pinned baseline, the [upstream user-space workflow](https://github.com/HighDelay/nvidia-macos-driver-nvk/blob/1dbd9aabf4a3f08a1ffc90e933be6bad471ecfdf/build/ci/userland.sh) also prepares Mesa, uses [Rust 1.100.1 as specified by CI](https://github.com/HighDelay/nvidia-macos-driver-nvk/blob/1dbd9aabf4a3f08a1ffc90e933be6bad471ecfdf/build/ci/common.sh), and performs additional build and signature checks. The standalone [translation library script](https://github.com/HighDelay/nvidia-macos-driver-nvk/blob/1dbd9aabf4a3f08a1ffc90e933be6bad471ecfdf/build/build_xlate_release.sh) sets its own default version.

For the release process, consult the [upstream development guide](https://github.com/HighDelay/nvidia-macos-driver-nvk/blob/1dbd9aabf4a3f08a1ffc90e933be6bad471ecfdf/DEVELOPING.md) and [plug-in build script](https://github.com/HighDelay/nvidia-macos-driver-nvk/blob/1dbd9aabf4a3f08a1ffc90e933be6bad471ecfdf/build/build_plugin_release.sh). Use a separate empty directory because some scripts export source from Git commits and clear build subdirectories. The procedure here omits full kernel linking, release signing and installation.

## 5. Check writes and readback on a real GPU

**Run this step only on a test machine with a working HighDelay installation.** Save your work first. These programs submit real GPU jobs. A driver fault can freeze the display. Stop at step 4 if NVAccel is inaccessible, a component below is missing or the machine has recently experienced black screens. Leave system security settings unchanged.

[probe_lab.sh](probe_lab.sh) uses two sets of trusted components already installed on the machine.

- From `/Library/GPUBundles/NVMTLDriver.bundle/Contents/MacOS`, it takes `nvmtl-air-dis` and the LLVM and zstd dynamic libraries under `air-runtime`. The script copies them into a new test directory and verifies the signatures on all three files. Signature verification alone cannot establish whether to trust a publisher.
- It uses `/Library/GPUBundles/nvmtl/libvulkan_nouveau.dylib` for NVK. The script checks the actual loaded paths in the logs. Release builds restrict custom ICD paths, so verify the result even after setting the environment variable.

```sh
bash probe_lab.sh "$lab/src" "$lab/headers/include" "$lab/build"
```

The script creates a private directory under `build/probes.XXXXXXXX` and compiles all four probes before running them one at a time. Each probe runs in a separate process. The script verifies the paths of the loaded plug-in, translation library and NVK library. It saves `summary.txt`, `SHA256SUMS` and each probe’s `.out`, `.err`, `.exit`, `.build.log` and `.driver.log` files there. It stops at the first error so unrun cases cannot count as passes.

| Probe | Variables | Pass criteria |
| --- | --- | --- |
| `test_compute_srgb_view` | RGBA and BGRA, binding the pipeline first or the texture first | Zero mismatched channels in all 4 cases |
| `test_surface_srgb_storage` | IOSurface and sRGB compute writes with different storage modes, row padding and consecutive frames | 8 passes, 0 failures |
| `test_unknown_texture_usage_gpu` | Declared or unknown texture usage, mipmaps and texture views | `errors=0` in all 8 cases |
| [surface-tail.m](surface-tail.m) | Exercises #91 and #92 together, once with direct dispatch and once with indirect dispatch | Both readbacks match the expected output below |

```text
direct pending=1 pages=1 write=0 stray=0 padding=0
indirect pending=1 pages=1 write=0 stray=0 padding=0
```

**Interpreting the combined test.** The probe creates a 4267 × 2439 BGRA8 sRGB image and changes only the bottom-right 16 × 8 pixels. Each row has 17,068 bytes of pixel data and a stride of 17,088 bytes. With the experiment’s 4,096-byte pages, the end of the final pixel extends 812 bytes beyond the whole-page range. Staging only the last row avoids an extra copy of the entire image. [See the calculation](../macOS-NVIDIA-GPU-Lab/upload/README.md).

`pending=1` indicates one pending item. `pages=1` means a host page object exists. The last three counters measure channel errors in the target region, changes outside it, and errors in row padding and guard regions. The test allows a difference of one level per channel in the target region and compares other regions byte for byte. This probe relies on internal fields specific to the tested revision. It selects the WindowServer code path inside its own process without attaching to the system WindowServer or capturing the desktop. Only this probe sets `NVMTL_NO_SURFACE_SHARE=1`. Keep the setting local to the probe.

## 6. Compare revisions and report results

### Three findings that need separate checks

- **Translator regressions.** The [individual #90 test](host-20261228.md) ran the same 5 targeted cases against the baseline and candidate. The baseline passed 3 and the candidate passed 5. In the [expanded set of 56 cases](rust-90.csv), they passed 52 and 54 respectively. Flat-array indexing and the public fixture count failed on both revisions. The 76 tests in step 3 exclude these Rust cases. The translator tests run from `translator/translator`. The step 4 build starts in `translator/wrapper`. Each has its own lockfile.
- **Page lifetime.** The #92 host bounds checks passed. The additional `test_host_pages_lease.py` still reported 3 failed assertions on both the baseline and the candidate. These results leave some page release questions open.
- **Whether #93 is active.** Step 5 uses the installed NVK library, so it cannot establish whether the NIR optimization is active. Prepare two Mesa builds, one with defaults and one with `NVK_EXTRA_PATCHES=nvk-nir-store-chain`. Run `python3 tools/nir-store-chain/run.py` once for each build, passing its `mesa/build` directory. Both require `compile_commands.json` and static NIR libraries. See the [instructions at the submitted revision](https://github.com/HighDelay/nvidia-macos-driver-nvk/blob/78f0045e92a3b8600074d4b48d74d5223dfe9501/tools/nir-store-chain/README.md) and [measurements for long and short store chains](../macOS-NVIDIA-GPU-Lab/compiler.md). Some short chains slowed down. Long-chain timings cannot predict game frame rates.

### Run a controlled A/B comparison

1. **Fix the inputs.** Record the OS, GPU, display arrangement, physical output, render dimensions, refresh rate and application version. On this machine, 2176 × 1224 HiDPI renders at 4352 × 2448 and sends a 2560 × 1440 signal at 100 Hz to the display.
2. **Change one thing at a time.** To isolate a single PR, add only its changes to the same baseline. Use the four-patch tree to check interactions. Keep two separate build directories and record the compiler versions, tree IDs and hashes of the files actually loaded.
3. **Verify correctness first.** Use identical test inputs and assertions. Flag comparisons where the earlier version lacks the required private fields or the probe itself. Check the written pixels, untouched regions and boundaries before measuring time.
4. **Separate timing phases.** Measure first frames, cache hits, fixed-size updates and window resizing separately. Alternate baseline and candidate run order. Record sample counts, medians, long frames and failures. The upload experiment times encoding, submission and waiting. It excludes image generation and readback. Step 5 checks correctness only. It cannot reproduce the speedup on the home page by itself.
5. **Check the application.** Compare WeChat, Preview and Quick Look with the same local image, outer preview window dimensions and display. Record click-to-window latency, animation completion and system counters separately. At 100 Hz each frame has a 10 ms budget. Applications may submit fewer than 100 frames per second.

### Troubleshooting

| Symptom | Next step |
| --- | --- |
| Missing commits, merge conflicts or a different tree ID | Check the [pinned inputs](reviews.csv) and full history. Branches may have moved. Save the failure details and leave the expected values intact. |
| `host_replay.py` reports a dirty checkout | Export a fresh checkout. Keep test results and builds outside the source directory. An individual PR’s merge ref may also have changed. |
| SDK or `@dynamic` line mismatch | Check the SDK that `xcrun` selected and the baseline revision. The workaround applies only to the verified declaration. |
| Cargo reports a missing offline package or a lockfile change | Check the toolchain, `CARGO_HOME`, network access and `wrapper` path. Fetch the locked dependencies again. Keep the original lockfile. |
| Missing NVAccel, unexpected loaded paths or missing logs | Stop after the build and confirm the origin of the installed driver and runtimes. Count a pass only when the output is correct and all three loaded paths match. |
| Correct output but desktop stutter persists | Keep separate samples for cold starts and repeated actions. Record the window’s pixel area, first submission and wait times. Consult the [hardware and application checklist](../COMPATIBILITY.en.md). |

### Copyable test report

```text
Research repository commit, driver tree ID, single PR or combined tree
macOS, CPU, GPU, SDK, Clang, Rust, Python
Application version, primary and secondary displays, logical and render sizes, refresh rate
Input, row stride, cache state, run order, samples per group
Loaded component versions, host test results, probe counters, skipped or unrun cases
Correctness differences, first frame, median of later frames, long frames, failure count
Shortest repeatable steps, conditions ruled out, remaining uncertainties
```

Share only the results needed to discuss the test, after removing personal information. Build logs can include local directories, device identifiers and run identifiers. Keep the raw logs private. Once you have saved the results you need, you can use Finder to delete the experiment directory printed in step 2. Cargo manages its shared dependency cache separately.

[Compatibility checklist](../COMPATIBILITY.en.md) · [Integration results](integration-20261228.md) · [Research home](../README.en.md)
