# HighDelay Fork 与补丁审阅地图

[中文复现指南](REPRODUCE.md) · [English reproduction guide](REPRODUCE.en.md) · [兼容性清单](../COMPATIBILITY.md) · [研究首页](../README.md)

[打开 dsk320 的 Fork](https://github.com/dsk320/nvidia-macos-driver-nvk) · [HighDelay 上游](https://github.com/HighDelay/nvidia-macos-driver-nvk) · [NullMoth 源项目](https://github.com/nullmoth/nvidia-macos-driver) · [本机研究时间线](../macOS-NVIDIA-GPU-Lab/history.md)

**从 PR 看代码，从时间线看实机经历。** 同一天的本地版可能含有多个第三方移植、调试代码和未提交实验。下面只跟踪 dsk320 提交的独立改动。状态截取于 2026-12-25，后续审阅与修订以 PR 链接为准。

[六项投稿的组合验证与 GitHub 第三轮结果](integration-20261228.md) · [单项复测](host-20261228.md) · [56 项翻译用例对照](rust-90.csv) · [复测工具](host_replay.py)

## 如何取到正确版本

本目录的 `fork` 是 Git 子模块，固定在整理时原有 Fork 的 [main 快照 945ebefc](https://github.com/dsk320/nvidia-macos-driver-nvk/commit/945ebefcd1e80b82db438202e732953eb9eeeb49)。这样保留 GitHub 识别的分叉关系，不在研究仓库重复导入所有源码。该快照早于下列投稿的合入，默认分支不能代表所有实验。只读报告不需要下载子模块。

在研究仓库根目录可按需取出 Fork。以下示例再将 #92 的投稿快照放进单独工作树，保留原来的检出状态。

```sh
git submodule update --init -- nvidia-macos-driver-nvk/fork
git -C nvidia-macos-driver-nvk/fork fetch origin perf/partial-page-last-row
git -C nvidia-macos-driver-nvk/fork worktree add --detach ../review-92 3e665f629714d59b2933a8ce83daf80aa9fd00a5
```

[reviews.csv](reviews.csv) 保存 PR 地址、状态、来源分支及提交哈希。最后一列为首轮 PR 的目标基线或第二轮对照时的目标提交。PR 的来源提交、合入后的提交和本地实验版三者可能不同。分支若已删除，可从上游 PR 的 Commits 或 Files changed 查看当时的改动。

## 第一轮 · 12 月 19 日已合并

| 上游 PR | 触发条件 | 修复重点 |
| --- | --- | --- |
| [#84](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/84) | UE 延迟渲染开启直接光照后 GPU 满载 | 翻译器折叠具有共同汇合点的小型 switch，减少无效控制流。[方向光对照](../UnrealEngine-NVIDIA-macOS/rendering.md) |
| [#85](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/85) | 常驻线程暂时持有 Metal 缓冲区 | 缩短临时引用生命周期。关注多轮后资源能否释放 |
| [#86](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/86) | UE 将缓冲纹理、三维纹理识别为二维 | 更新反射中纹理维度及数组标志，另保留真实行跨度问题 |
| [#87](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/87) | NoCopy 缓冲区的释放回调和 GPU 使用重叠 | 等待底层导入不再使用这块内存。验证回调时序、参数与调用次数 |
| [#88](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/88) | JetBrains Runtime 按钮出现分段缺口 | 限定不透明遮罩采样中心，避免全局改变纹理坐标 |

参见 [v3.4.2-nvk 更新记录](https://github.com/HighDelay/nvidia-macos-driver-nvk/blob/v3.4.2-nvk/CHANGELOG.md)。这些修改由项目维护者审阅合入。上游后续可能再次调整实现。

## 第二轮 · 提交时均为公开待审 PR

| 上游 PR | Fork 来源分支 | 验证和保留问题 |
| --- | --- | --- |
| [HighDelay #90](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/90) | [间接采样与只写指针](https://github.com/dsk320/nvidia-macos-driver-nvk/tree/fix/indirect-opaque-dead-stores) | 5 项新回归均通过，相邻测试仍有 1 项基线同样失败。[说明](../macOS-NVIDIA-GPU-Lab/compiler.md) |
| [HighDelay #91](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/91) | [计算着色器 sRGB 视图](https://github.com/dsk320/nvidia-macos-driver-nvk/tree/fix/compute-srgb-views) | 直接调度 46 例，52,224 个像素。[后续补测了间接调度](integration-20261228.md)。[纹理实验](../macOS-NVIDIA-GPU-Lab/simulator/) |
| [HighDelay #92](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/92) | [只中转末行](https://github.com/dsk320/nvidia-macos-driver-nvk/tree/perf/partial-page-last-row) | 288 帧像素对照。主机页租约的 3 项既有静态失败在两端相同。[数据](../macOS-NVIDIA-GPU-Lab/upload/) |
| [HighDelay #93](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/93) | [限制 NIR 长写入链的扫描](https://github.com/dsk320/nvidia-macos-driver-nvk/tree/perf/nir-store-chains) | 通过现有构建选项供试用。大样本改善，短样本可变慢。[CPU 计时](../macOS-NVIDIA-GPU-Lab/compiler.md) |
| [mickys/nvenc #5](https://github.com/mickys/nvenc/pull/5) | [AV1 和 VP9 部分初始化清理](https://github.com/dsk320/nvenc/tree/fix/partial-decoder-open) | 模拟资源不足后验证文件描述符回到初值。[回收测试](../macOS-NVIDIA-GPU-Lab/video/) |
| [mickys/nvenc #6](https://github.com/mickys/nvenc/pull/6) | [隔离 AV1 会话工作区](https://github.com/dsk320/nvenc/tree/fix/av1-session-scratch) | 两个独立会话并发，逐帧比较亮度和色度。单个解码器的调用仍需协调。[公开探针](../macOS-NVIDIA-GPU-Lab/video/) |

四项驱动提案各自只含一个提交，和 HighDelay `1dbd9aab` 对照。分支使用较早的共同祖先，检查过各自与目标分支的合并结果，未提交工作流改动。#91 和 #92 用 SDK 26.2 构建时，在两边独立测试副本中临时省略缺失声明的 `supportsPlacementSparse` 项。投稿没有修改 SDK 兼容声明。

另两项故障在 [mickys/nvenc 原仓库](https://github.com/mickys/nvenc) 的解码器中就能复现，因此使用[独立视频 Fork](https://github.com/dsk320/nvenc)向该库投稿。未向多个项目重复投相同代码。

## 哪些仍留在实验记录里

原生与 HiDPI 指针、睡眠恢复、WindowServer 多轮调度、整机端口、风扇遥测和 UE 启动器都有较强的本机条件。另有一些实验只在合成用例中改善，真实应用仍慢。保留出处、反例和测试方法，等边界清楚再拆分投稿。审阅驱动代码可先看 [HighDelay 投稿规则](https://github.com/HighDelay/nvidia-macos-driver-nvk/blob/main/CONTRIBUTING.md)，项目许可和第三方归属以各上游文件为准。
