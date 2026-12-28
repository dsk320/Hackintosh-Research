![Hackintosh Research · ThinkStation P360 与 RTX 3080](macOS-NVIDIA-GPU-Lab/figures/p360.svg)

<p align="center">
  <a href="ThinkStation-P360-Hackintosh/"><img src="macOS-NVIDIA-GPU-Lab/figures/badge-cpu.svg" alt="Intel Core i9-12900K"></a>
  <a href="macOS-NVIDIA-GPU-Lab/"><img src="macOS-NVIDIA-GPU-Lab/figures/badge-gpu.svg" alt="GeForce RTX 3080"></a>
  <a href="UnrealEngine-NVIDIA-macOS/"><img src="macOS-NVIDIA-GPU-Lab/figures/badge-ue.svg" alt="Unreal Engine 5.7.4"></a>
  <a href="ThinkStation-P360-Hackintosh/display.md"><img src="macOS-NVIDIA-GPU-Lab/figures/badge-display.svg" alt="2560 × 1440，100 Hz"></a>
  <a href="ThinkStation-P360-Hackintosh/storage.md"><img src="macOS-NVIDIA-GPU-Lab/figures/badge-os.svg" alt="Intel macOS 15.8.4"></a>
</p>

**中文 · [English](README.en.md)**　|　[兼容性清单](COMPATIBILITY.md) · [驱动复现指南](nvidia-macos-driver-nvk/REPRODUCE.md)

# ThinkStation P360 上的 macOS 研究

**P360 启动配置**　[下载脱敏 EFI 生成包](https://github.com/dsk320/Hackintosh-Research/releases/tag/p360-oc109-r1) · [分步安装与恢复](ThinkStation-P360-Hackintosh/OpenCore/README.md) · [硬件与 BIOS 核对](ThinkStation-P360-Hackintosh/OpenCore/HARDWARE.md)。先生成自己的身份，再用独立 U 盘验证。

为什么开着方向光，虚幻编辑器就只剩不到 2 FPS？为什么一张尺寸更小的图，上传反而慢了十几倍？这里记录了在同一台 RTX 3080 工作站上，从复现问题、修改驱动到验证补丁的过程。

[性能对比](#性能对比)　·　[研究目录](#研究目录)　·　[研究时间线](#研究时间线)　·　[复核数据](#复核数据)　·　[补丁与审阅](nvidia-macos-driver-nvk/)

## 性能对比

<picture>
  <source media="(max-width: 1023px)" srcset="macOS-NVIDIA-GPU-Lab/figures/results-mobile.svg">
  <img width="100%" src="macOS-NVIDIA-GPU-Lab/figures/results.svg" alt="UE 方向光修复前后平均帧率为 1.76 和 92.075 FPS。BGRA8 单图上传与拷贝中位耗时为 51.42 和 3.16 毫秒。">
</picture>

**UE 方向光**　几个着色器分支最终走到同一处，翻译器却为它们生成了庞大的状态机。[合并这些分支](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/84)后，保留延迟渲染和动态阴影，小型 Start 关卡从 **1.76 升至 92.075 FPS**。固定机位，修复前每轮约 5 秒，修复后约 60 秒。大型工程仍需单独测量。[实验过程](UnrealEngine-NVIDIA-macOS/rendering.md) · [各轮汇总](UnrealEngine-NVIDIA-macOS/measurements.csv)

**大图上传**　最后一行有 812 字节超出整页导入范围，原路径会复制整张图。改成只中转末行后，4267 × 2439 的单图更新从 **51.42 降至 3.16 ms**。更大的 4352 × 2448 对照图只从 3.67 变到 3.66 ms。每版取 16 个非首帧更新样本的中位数。[288 帧实验](macOS-NVIDIA-GPU-Lab/upload/) · [分组数据](macOS-NVIDIA-GPU-Lab/upload/summary.csv)

> **上传快了，微信开图还会卡吗？** 在 RC25 的 6 次开图中，仍然每次都记录到一次至少 10 ms 的等待。上图测的是独立进程里的合成图上传与拷贝，微信窗口出现、动画和 GPU 等待需要分别测量。[查看微信、预览与快速查看的同尺寸对照](macOS-NVIDIA-GPU-Lab/presentation.md)

## 研究目录

先看 [40 项兼容性清单](COMPATIBILITY.md)，按功能查可用条件与未解决问题。想在自己的机器上复核结果，可按[复现指南](nvidia-macos-driver-nvk/REPRODUCE.md)从离线数据检查开始，再按条件编译和测试。

| 方向 | 从这里开始 |
| --- | --- |
| [显卡驱动实验](macOS-NVIDIA-GPU-Lab/) | [着色器编译](macOS-NVIDIA-GPU-Lab/compiler.md) · [模拟器与纹理](macOS-NVIDIA-GPU-Lab/simulator/) · [视频解码](macOS-NVIDIA-GPU-Lab/video/) · [可复算数据](macOS-NVIDIA-GPU-Lab/data/) |
| [P360 整机适配](ThinkStation-P360-Hackintosh/) | [前后 USB 端口](ThinkStation-P360-Hackintosh/usb.md) · [双启动、存储与 PD26](ThinkStation-P360-Hackintosh/storage.md) · [HiDPI 与指针](ThinkStation-P360-Hackintosh/display.md) |
| [Unreal Engine 5.7.4](UnrealEngine-NVIDIA-macOS/) | [方向光与纹理绑定](UnrealEngine-NVIDIA-macOS/rendering.md) · [Intel 版启动崩溃](UnrealEngine-NVIDIA-macOS/startup.md) · [MCP 与自动化](UnrealEngine-NVIDIA-macOS/mcp.md) |
| [上游贡献记录](nvidia-macos-driver-nvk/) | [HighDelay 的独立 Fork](https://github.com/dsk320/nvidia-macos-driver-nvk) · [11 项投稿快照](nvidia-macos-driver-nvk/reviews.csv) · [#90 和 #92 单独复测](nvidia-macos-driver-nvk/host-20261228.md) |

## 研究时间线

2026 年 12 月，按研究阶段排列。RC 是这台机器上的实验编号，部分候选只做了隔离测试。

<picture>
  <source media="(max-width: 1023px)" srcset="macOS-NVIDIA-GPU-Lab/figures/timeline-mobile.svg">
  <img width="100%" src="macOS-NVIDIA-GPU-Lab/figures/timeline.svg" alt="12 月 16 至 18 日初期适配，19 日排查资源释放，21 日研究模拟器，22 日优化桌面合成，23 至 25 日跟踪图片预览，28 日联合验证六项投稿。">
</picture>

[RC2 到 RC25 完整历程](macOS-NVIDIA-GPU-Lab/history.md)　·　[12 月 28 日六项补丁组合验证](nvidia-macos-driver-nvk/integration-20261228.md)

<details>
<summary>展开六个阶段的发现和未解决问题</summary>

| 12 月 | 实验记录 |
| --- | --- |
| 16–18 日 | **初期适配**　先分开测 Metal、WebGL 和虚拟机。HiDPI 下指针大小修好后，右下角点击仍错位，继续核对[硬件视口与坐标换算](ThinkStation-P360-Hackintosh/display.md)。 |
| 19 日 | **RC3–9**　检查 GPU 尚在使用的内存何时才能释放。测试解码池时发现并发画面损坏和打开失败后资源泄漏，后来在[视频库原版](macOS-NVIDIA-GPU-Lab/video/)复现。 |
| 21 日 | **RC10–14**　[同一大型着色器](macOS-NVIDIA-GPU-Lab/simulator/)的基础管线和 8×8×1 变体一起冷编译，三轮合计耗时的中位数从 31.49 秒缩至 3.71 秒。[独立的 NIR 测试](macOS-NVIDIA-GPU-Lab/compiler.md)中，长序列加快，短序列反而变慢。模拟器黑色壁纸的原因仍未确认。 |
| 22 日 | **RC15–18**　4352 × 2448 半浮点图像每行额外填充 256 字节，5 次[读回对照](macOS-NVIDIA-GPU-Lab/history.md)的中位耗时从 312.20 降至 5.07 ms。这项结果只覆盖该布局。 |
| 23–25 日 | **RC19–25**　从着色器、窗口缩放追到图像上传。早期组合一次对照为 55.56 → 2.28 ms。首页图表采用后来[单独移植的末行补丁](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/92)的多轮中位数。 |
| 28 日 | **组合验证**　4 个显卡补丁按 24 种顺序合并，最终源码树一致。GPU 联合测试沿用原有 NVK 库，未启用 #93 的可选优化。2 个视频补丁联合测试，[304 帧](macOS-NVIDIA-GPU-Lab/video/pair-20261228.csv)与参考输出一致。 |

</details>

## 复核数据

在仓库根目录用 Python 3.9 或更新版本运行以下命令，离线核对链接、计数与测量数据。无需安装显卡驱动或授予管理员权限。

```sh
python3 -B verify.py
```

**测试环境**　ThinkStation P360 Tower，Core i9-12900K，GeForce RTX 3080，macOS 15.8.4 x86_64，HighDelay NVK 分支。主屏输出 2560 × 1440、100 Hz，部分实验接入副屏。各阶段的缓存、连接方式及测量时长见对应记录。

**证据范围**　实机数据来自这台工作站。隔离测试使用独立进程、合成数据或测试构建。主观观察与计时结果分开记录，保留未复现的问题和性能倒退。

## 发布范围和归属

- 本仓库由 dsk320 整理，使用 Codex 协助编写工具、分析与撰写。感谢 [NullMoth](https://github.com/nullmoth/nvidia-macos-driver)、[HighDelay](https://github.com/HighDelay/nvidia-macos-driver-nvk) 及各原始提交者。移植、上游原作、本地修复和测量分开标注。
- 这里保留研究资料和小型可复现实验。驱动改动通过各上游分支维护，各自沿用对应仓库许可。P360 提供脱敏 EFI 模板、工具和固定版本组件清单。个人设备身份、系统卷驱动安装包、Apple 或 Epic 运行时、原始故障日志、应用缓存和用户图片均未收录。
- 仅用自己的设备数据复核。公开问题时提供系统版本、显卡型号、分辨率、可复现步骤和汇总数值即可。请勿附上个人凭据、序列号、设备唯一标识或私有工程。
