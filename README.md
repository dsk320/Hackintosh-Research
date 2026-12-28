# ThinkStation P360 上的 macOS 研究

一台 Intel 工作站、一块 RTX 3080。从显卡驱动能点亮屏幕开始，到排查着色器、窗口合成和应用兼容性。记录 **2026 年 12 月 16 日至 25 日** 这轮实验中能重做的步骤、失败的假设和可复核的数据。

| 研究目录 | 适合从哪里读 |
| --- | --- |
| [macOS-NVIDIA-GPU-Lab](macOS-NVIDIA-GPU-Lab/) | [RC2～RC25 实验时间线](macOS-NVIDIA-GPU-Lab/history.md)，[图片预览延迟对照](macOS-NVIDIA-GPU-Lab/presentation.md)，[可重算数据](macOS-NVIDIA-GPU-Lab/data/) |
| [ThinkStation-P360-Hackintosh](ThinkStation-P360-Hackintosh/) | [前后 USB 对照](ThinkStation-P360-Hackintosh/usb.md)、[双启动、存储与 PD26](ThinkStation-P360-Hackintosh/storage.md)、[显示与缩放](ThinkStation-P360-Hackintosh/display.md) |
| [UnrealEngine-NVIDIA-macOS](UnrealEngine-NVIDIA-macOS/) | [方向光性能与纹理绑定](UnrealEngine-NVIDIA-macOS/rendering.md)、[Intel 版启动崩溃记录](UnrealEngine-NVIDIA-macOS/startup.md)、启动与计时工具 |
| [nvidia-macos-driver-nvk](nvidia-macos-driver-nvk/) | [dsk320 的独立 GitHub Fork](https://github.com/dsk320/nvidia-macos-driver-nvk)、补丁分支及上游审阅记录 |

[12 月 28 日 · 六个补丁的组合验证和第三轮 CI 结果](nvidia-macos-driver-nvk/integration-20261228.md) · [#90 和 #92 单独复测](nvidia-macos-driver-nvk/host-20261228.md)

## 最值得复查的结果

- **UE 方向光**　同机小关卡中，延迟渲染从约 1.76 FPS 到 92.08 FPS。保留动态阴影，未由此推算大型项目性能。[已合并的翻译器修复](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/84)
- **桌面合成**　4267 × 2439 BGRA 合成图某条更新路径从 55.56 ms 到 2.28 ms。但微信开图后仍会等待，必须分开测窗口出现、动画和 GPU 上传。
- **编译时间**　长数组写入会让两个 NIR 优化反复扫描旧候选。限制历史长度后，大样本获益，小样本可能变慢。保留了冷编译与纯 CPU 测试的差别。

## 环境与证据

ThinkStation P360 Tower，Core i9-12900K，GeForce RTX 3080，macOS 15.8.4 x86_64。主屏 2560 × 1440、100 Hz，部分实验只接主屏，部分另接副屏。采用 HighDelay 的 NVK 分支，在多个本地候选版上验证。RC 号只标记这台工作站的迭代，不能代指上游版本。不同日期的测试不能拼成一次端到端基准。

**实机**表示在这台工作站上运行过。**隔离测试**使用独立进程、人工生成的数据或测试构建。**观察**仅描述现象。报告里单列了未复现、未解决与性能倒退。

使用 Python 3.9 或更新版本，在仓库根目录运行 `python3 -B verify.py` 可检查数据、站内链接和一些基本约束，不需要驱动、网络或管理员权限。

## 发布范围和归属

- 本仓库由 dsk320 整理，使用 Codex 协助编写工具、分析与撰写。感谢 [NullMoth](https://github.com/nullmoth/nvidia-macos-driver)、[HighDelay](https://github.com/HighDelay/nvidia-macos-driver-nvk) 及各原始提交者。移植、上游原作、本地修复和测量分开标注。
- 这里保留研究资料和小型可复现实验。驱动改动通过各上游分支维护，各自沿用对应仓库许可。没有提供完整 EFI、系统驱动二进制、Apple 或 Epic 运行时、原始故障日志、应用缓存或用户图片。
- 仅用自己的设备数据复核。公开问题时提供系统版本、显卡型号、分辨率、可复现步骤和汇总数值即可。请勿附上个人凭据、序列号、设备唯一标识或私有工程。
