# ThinkStation P360 compatibility checklist

[Research home](README.en.md) · [中文](COMPATIBILITY.md) · [Reproduce the tests](nvidia-macos-driver-nvk/REPRODUCE.en.md)

**December 16–28, 2026.** These 40 checks cover one ThinkStation P360 Tower with a Core i9-12900K, a GeForce RTX 3080, Intel macOS 15.8.4 and HighDelay’s NVK fork. The primary display ran at 2560 × 1440 and 100 Hz. The rows combine observations from different stages of the project. [RC2 through RC25](macOS-NVIDIA-GPU-Lab/history.md) identify local experiments. Some builds ran only in a separate test process. The linked lab notes are in Chinese.

[Boot](#hardware-and-boot) · [Displays](#displays-and-multiple-monitors) · [Graphics](#graphics-and-desktop) · [UE and Rider](#unreal-engine-and-rider) · [VMs and disks](#virtualization-and-storage) · [Simulator and media](#simulator-and-media) · [Sleep](#display-sleep-and-system-wake) · [Retesting](#compare-your-results)

**40 checks**　7 working · 20 conditional · 9 with known issues · 4 unverified. The tests differ in scope, so these counts cannot establish an overall success rate.

| Status | What the evidence supports |
| --- | --- |
| **Working** | The test produced the expected result on this machine under the conditions listed. |
| **Conditional** | The result depends on a specific configuration or patch, or the test covered only part of the feature. |
| **Known issue** | A visible defect, failure or significant stall occurred. The available evidence cannot confirm a lasting fix. |
| **Unverified** | A hardware test or a meaningful comparison is still missing. |

> **Two risks to check first.** The screen has stayed black after both [display sleep and full system sleep](ThinkStation-P360-Hackintosh/README.md). A paused [Parallels Desktop 26 VM](ThinkStation-P360-Hackintosh/storage.md) can retain exclusive access to physical disks. Shut down Windows normally inside the VM before booting the same installation directly on the PC.

## Hardware and boot

| Feature | Status | Observations and checks |
| --- | --- | --- |
| [OpenCore boot](ThinkStation-P360-Hackintosh/README.md) | Working | macOS booted from the separate OCSTART partition. Check which entry the firmware selected and which configuration loaded. New files on disk may take effect only on the next boot. |
| [Hybrid CPU scheduling](ThinkStation-P360-Hackintosh/README.md) | Conditional | Configuration B used CpuTopologyRebuild 2.0.2 in its default mode. No performance comparison controlled for both temperature and power policy. |
| [Intel integrated graphics acceleration](ThinkStation-P360-Hackintosh/README.md) | Unverified | The graphics measurements used the RTX 3080. The integrated GPU received no separate acceleration test. |
| [USB port mapping](ThinkStation-P360-Hackintosh/usb.md) | Conditional | The map uses 15 logical ports. Each of the four front USB-A ports and the front USB-C port has two paths. The four rear USB-A ports retain USB 2.0, and the internal card reader uses the remaining port. Check the map with the [read-only utility](ThinkStation-P360-Hackintosh/check_map.py). |
| [Front USB transfer speeds](ThinkStation-P360-Hackintosh/usb.md) | Unverified | The mouse test covered only USB 2.0. Check the negotiated speed at each port with a SuperSpeed storage device and a suitable cable. Test both USB-C plug orientations. |
| [PCIe Ethernet detection](ThinkStation-P360-Hackintosh/README.md) | Conditional | Only the link-change property for this machine’s RP13 device changed. Check driver binding, the ejectable flag, the default route and actual traffic separately. No throughput data exists for the disconnected adapter. |
| [Internal speaker](ThinkStation-P360-Hackintosh/README.md) | Known issue | The speaker worked when Windows booted natively. Unmuting macOS did not restore sound. Pin routing, codec layout and amplifier control remain possible causes. |
| [Fan speed readings](ThinkStation-P360-Hackintosh/README.md) | Known issue | The read-only driver matched the device, but 31 queries over 75 seconds returned no valid RPM on any of the four channels. Temperature readings cannot establish fan speed. Factory fan control remains in place. |

## Displays and multiple monitors

| Feature | Status | Observations and checks |
| --- | --- | --- |
| [Native mode on the primary display](ThinkStation-P360-Hackintosh/display.md) | Working | The display ran at 2560 × 1440 and 100 Hz. The [read-only script](ThinkStation-P360-Hackintosh/display_modes.swift) reports logical size, render size and refresh rate. A reading of 0 Hz means the rate is unknown. |
| [HiDPI modes](ThinkStation-P360-Hackintosh/display.md) | Conditional | After reconnecting the display, macOS listed 2048 × 1152, 2176 × 1224 and 2304 × 1296 at 100 Hz. The 2176 × 1224 mode rendered at 4352 × 2448. Applications may still submit fewer than 100 frames per second. |
| [Pointer and click alignment](ThinkStation-P360-Hackintosh/display.md) | Working | An early patch scaled coordinates twice, confining the pointer to the top left. After correcting the viewport calculation, clicks reached the lower right of the primary display and the menu opened beside the pointer. Manual checks sampled only a few locations. |
| [Moving between displays](macOS-NVIDIA-GPU-Lab/presentation.md) | Conditional | Repeated WeChat photo previews looked smoother on the secondary display. With RC22, the primary display still stuttered after disconnecting the second monitor. Use the same image and window size on each screen, then check the pointer hotspot as it crosses displays. |
| [Switching resolution while running](ThinkStation-P360-Hackintosh/display.md) | Known issue | Switching between native and HiDPI modes has left the screen black. Keep a recovery option available and avoid repeated mode changes on an unattended machine. |

## Graphics and desktop

| Feature | Status | Observations and checks |
| --- | --- | --- |
| [Metal and GPU timing](ThinkStation-P360-Hackintosh/display.md) | Conditional | With per-process statistics enabled, one Metal test reported about 4.138 ms, consistent with the GPU timestamps. Activity Monitor’s GPU percentage cannot tell you how much of the card’s peak compute throughput a process used. |
| [Safari WebGL](ThinkStation-P360-Hackintosh/display.md) | Conditional | Safari 18.6 could read back Canvas 2D pixels but lost both WebGL 1 and 2 contexts. The test page returned WebGL pixels again with Safari 27.3, HighDelay 3.4.1-nvk and NVWebKitFixup 0.2.2. |
| [Other WebKit clients](ThinkStation-P360-Hackintosh/display.md) | Unverified | Check the runtime each client loads, then create a WebGL context, draw and read back pixels in that client. The Safari result covers Safari alone. |
| [Live window resizing](macOS-NVIDIA-GPU-Lab/history.md) | Known issue | In RC20, the longest call during the first resize fell from 303.53 to 195.67 ms. During continuous resizing, the 95th percentile rose from 11.78 to 11.98 ms, still above the 10 ms budget at 100 Hz. |
| [Large image uploads](macOS-NVIDIA-GPU-Lab/upload/README.md) | Conditional | Isolating RC23’s last-row change brought the median update time for one 4267 × 2439 image down from 51.42 to 3.16 ms. The 4352 × 2448 control barely changed. A mixed workload showed a latency spike. |
| [WeChat photo previews](macOS-NVIDIA-GPU-Lab/presentation.md) | Known issue | System-wide counters recorded one wait of at least 10 ms in each of six RC25 trials. The wait durations did not explain why one photo felt slower. Hold the outer window size and cache state constant, then time window appearance and animation separately. |
| [Buffer release](macOS-NVIDIA-GPU-Lab/history.md) | Conditional | RC3 changed the order of NoCopy buffer release. In 2,048 concurrent checks on RC11, no callback ran early or twice. Long-term memory growth still needs monitoring. |

## Unreal Engine and Rider

| Feature | Status | Observations and checks |
| --- | --- | --- |
| [Starting UE 5.7.4](UnrealEngine-NVIDIA-macOS/startup.md) | Conditional | Launching the Intel build directly triggered an assertion on the NVIDIA adapter name. A separate failure occurred while releasing a Mach port during early startup. The editor started once with `-ansimalloc`. Investigate the two failure paths separately. |
| [Directional light and dynamic shadows](UnrealEngine-NVIDIA-macOS/rendering.md) | Working | With Metal SM5 and deferred rendering in the small Start level, the directional light fix raised the frame rate from 1.76 to 92.075 FPS at the same camera position. Shadows moved as the sun rotated. |
| [Texture types and row pitch](UnrealEngine-NVIDIA-macOS/rendering.md) | Conditional | Type mismatches fell from 78 to zero across 368 bindings. Three row-pitch warnings still reproduce. Check color patches, highlights and shadows, then verify row pitch separately. |
| [Large projects and advanced effects](UnrealEngine-NVIDIA-macOS/rendering.md) | Unverified | The small level ran with Nanite, Lumen, hardware ray tracing and tone mapping disabled. Performance and stability with these features enabled remain untested. |
| [Unreal-MCP 0.40.1](UnrealEngine-NVIDIA-macOS/mcp.md) | Working | The connection exposed 31 tools. Read-only queries returned the Start map and a count of 15 actors. When switching projects, first confirm the map name and actor count with read-only queries. |
| [Rider button rendering](nvidia-macos-driver-nvk/README.md) | Conditional | RC2 included a Java2D mask adjustment. Patch #88 corrects sampling only for a particular opaque mask. Keep the runtime version and display scale fixed when inspecting rounded corners and gaps inside buttons. |

## Virtualization and storage

The [Parallels Desktop 26.5.0 test configuration](ThinkStation-P360-Hackintosh/storage.md) used 12 virtual processors, 32 GB of RAM, automatic graphics memory allocation and vertical sync. The host ran at 2048 × 1152 HiDPI and 100 Hz.

| Feature | Status | Observations and checks |
| --- | --- | --- |
| [Parallels startup and 3D acceleration](ThinkStation-P360-Hackintosh/storage.md) | Conditional | An earlier configuration crashed during graphics submission. A separate stall occurred while requesting exclusive access to the optical drive. After the compatibility update, a diskless VM reached UEFI at the highest 3D setting. The next test booted the physical Windows installation in the VM. |
| [Direct3D 11](ThinkStation-P360-Hackintosh/storage.md) | Working | With software fallback disabled at feature level 11_0, the test cleared and copied an 8 × 8 RGBA8 image and verified every pixel on readback, both before and after sign-in. |
| [Windowed and full-screen refresh](ThinkStation-P360-Hackintosh/storage.md) | Conditional | Windows reported 100 Hz in both modes. A 384 × 84 test window on the full-screen guest desktop reached about 99.1 FPS. The test did not measure sustained frame rates in games or across the whole desktop. |
| [NTFS data disk](ThinkStation-P360-Hackintosh/storage.md) | Conditional | Native Windows and the VM share the same D drive. macOS automount is disabled for that volume. Check which system holds the disk and never force a mount on the Mac while the VM owns it. |
| [SATA optical drive](ThinkStation-P360-Hackintosh/storage.md) | Known issue | Roughly one command aborted per second. The device-specific macOS matching rule passed offline checks only. Recheck after a cold boot. Optical drive passthrough in Parallels and disc reads under native Windows remain unverified. |

## Simulator and media

These tests used Xcode 26.3 and the 26.3 Simulator runtime. Both simulated devices reported a maximum refresh rate of 60 Hz while the main display ran at 100 Hz.

| Feature | Status | Observations and checks |
| --- | --- | --- |
| [iPad mini list scrolling](macOS-NVIDIA-GPU-Lab/simulator/README.md) | Working | The test recorded 960 refresh callbacks in 16 seconds. A separate test showed 840 consecutive numbered frames. This result covers only the test content inside Simulator. |
| [iPhone 16e wallpaper](macOS-NVIDIA-GPU-Lab/simulator/README.md) | Conditional | The background still appeared black after RC5. On RC12, color was visible by about 111 seconds on first launch and by about 24 seconds with the cache retained. These observations establish neither the root cause nor the exact loading time. |
| [Waiting for a drawable](macOS-NVIDIA-GPU-Lab/simulator/README.md) | Known issue | The RC13 HiDPI sample contained 13 frame intervals over 25 ms. In 10 of them, acquiring the drawable took longer than one frame. RC14 covered only an isolated surface test. A full run under matching conditions is still missing. |
| [ASTC decoding](macOS-NVIDIA-GPU-Lab/simulator/README.md) | Conditional | Floating-point readback matched the CPU model in 14 cases. Across 12 nonuniform blocks, 57 channel values still differed by one level from Arm’s 8-bit reference. |
| [sRGB compute writes](nvidia-macos-driver-nvk/integration-20261228.md) | Conditional | In the combined build containing #91, direct and indirect dispatch both passed checks for writes in the lower right, untouched pixels and row padding. Coverage extends only to the tested 2D textures and views. |
| [Concurrent AV1 decoding](macOS-NVIDIA-GPU-Lab/video/README.md) | Conditional | The test loaded the patched library in isolation. Across 16 runs of two parallel sessions, all 256 frames from the 8-bit and 10-bit tests matched FFmpeg. Callers must still coordinate concurrent access to a single decoder. |
| [AV1 and VP9 error recovery](nvidia-macos-driver-nvk/integration-20261228.md) | Conditional | The file descriptor count returned to baseline after all 13 induced resource failures. All 48 frames in five recovery cases matched the reference, including eight decoded before resizing and 40 on retry. Long browser playback sessions require separate testing. |

## Display sleep and system wake

| Feature | Status | Observations and checks |
| --- | --- | --- |
| [Restoring the display](macOS-NVIDIA-GPU-Lab/history.md) | Known issue | The picture has failed to return after display sleep. W1 checks the display audio connection. W2 revalidates the mode ID only after a successful wake and a unique display timing match. |
| [Resuming from system sleep](ThinkStation-P360-Hackintosh/README.md) | Known issue | A black screen after sleep required a forced shutdown. The SATA controller also logged a power transition failure. The evidence does not isolate one cause. Disabling automatic display sleep only reduces the chances of triggering the problem. |

Before retesting, save your work, shut down any VM using physical disks and prepare independent recovery media. Record separately whether the screen turned off, whether the computer entered sleep and whether it responded after waking. After a black screen or storage warning, check disk health before continuing. Avoid repeated forced shutdowns.

## Compare your results

1. Record the OS version, GPU, primary and secondary display modes, app version and cache state. Confirm which driver each application and the compositor actually loaded before comparing versions.
2. Run `python3 -B verify.py` from the repository root to check the archived data offline. Test hardware functionality and application behavior on the target machine.
3. [Explore the experiments](macOS-NVIDIA-GPU-Lab/README.md) · [Trace patch origins](nvidia-macos-driver-nvk/README.md) · [Reproduce the tests](nvidia-macos-driver-nvk/REPRODUCE.en.md)
