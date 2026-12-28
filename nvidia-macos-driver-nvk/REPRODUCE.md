# 复现 HighDelay 的四项驱动实验

[研究首页](../README.md) · [English](REPRODUCE.en.md) · [兼容性清单](../COMPATIBILITY.md) · [投稿索引](README.md) · [组合验证记录](integration-20261228.md)

同一台 RTX 3080 上，4267 × 2439 的图像上传曾经比更大的 4352 × 2448 图像慢约 14 倍。如果只想核对这组数字，从第 1 步开始即可。有 Intel Mac 和编译环境的读者可以继续验证补丁。第 5 步需要已经能使用 HighDelay 的显卡。

| 想回答的问题 | 做到哪一步 | 所需环境 |
| --- | --- | --- |
| 首页上的帧率、耗时、校验结果能否从数据重算？ | [1 · 离线复算](#1-先核对公开数据) | Python 3.9 以上，标准库 |
| 四个 PR 能否得到同一份源码？ | [2 · 核对并导出](#2-固定源码与合并顺序) | Python 和支持 `merge-tree --write-tree` 的 Git，本次用 2.50.1 |
| 边界检查和上游主机测试是否通过？ | [3 · 主机测试](#3-在主机上验证边界与回归) | Intel macOS、Xcode、Python 3.11 以上 |
| 能否编出 Metal 插件和着色器翻译库？ | [4 · 独立构建](#4-编译独立插件与翻译库) | 再加 macOS SDK 26.2、Rust 和 Cargo 1.98.1 |
| 本次编译的代码是否真的处理了指定像素？ | [5 · 显卡验证](#5-用真实显卡检查写入与回读) | 再加可用的 HighDelay、NVAccel、NVK 和 AIR 运行库 |

**复现范围**　这里构建的是 2026 年 12 月 28 日联合实验的两个用户态组件。RC2 到 RC25 是[这台机器的研究编号](../macOS-NVIDIA-GPU-Lab/history.md)，其中有其他补丁、配置和未采用的实验。仓库不提供整套 RC25 安装包。复现流程无需管理员权限，不改 EFI、内核集合、系统插件或桌面进程。

**2026 年 12 月 28 日复测**　组合源码通过 76 项主机检查、两组旋转脚本和 20 项 Wine 组件包测试。RTX 3080 上的 4 个探针共 22 组用例全部通过，逐进程核对了插件、翻译库与 NVK 的实际加载路径。此轮未启用 #93 的可选 Mesa 优化。 [版本对照、排错和复测模板](#6-如何比较版本并报告结果)

## 1 先核对公开数据

在新的工作目录下载研究仓库。已有副本时直接在仓库根目录开始，记下当前提交。无需初始化 Fork 子模块。

```sh
git clone https://github.com/dsk320/Hackintosh-Research.git
cd Hackintosh-Research
git rev-parse HEAD
python3 -B verify.py
```

也可以分开运行。每条命令只使用归档里的数据。

```sh
python3 -B macOS-NVIDIA-GPU-Lab/upload/verify.py
python3 -B UnrealEngine-NVIDIA-macOS/frames.py --summary UnrealEngine-NVIDIA-macOS/measurements.csv
python3 -B macOS-NVIDIA-GPU-Lab/data/recalculate.py
python3 -B macOS-NVIDIA-GPU-Lab/simulator/verify.py
```

- [大图上传](../macOS-NVIDIA-GPU-Lab/upload/)有 288 帧原始计时，单独修复末行后，4267 × 2439 单图更新中位数从 51.42 降至 3.16 ms。每版取 16 次非首帧更新。对照图从 3.67 变为 3.66 ms。
- [UE 方向光](../UnrealEngine-NVIDIA-macOS/rendering.md)有每轮汇总。可用帧间隔总数除以持续时间核对平均帧率。修复后 60 秒记录 5,525 个间隔，按实际用时约为 92.075 FPS。汇总表不能重建每一帧。
- [微信开图](../macOS-NVIDIA-GPU-Lab/presentation.md)使用全局计数器和窗口时间。RC25 的 6 次都出现至少 10 ms 的等待，无法单凭这一计数把时间归到微信或驱动中的某一个函数。

## 2 固定源码与合并顺序

下面各节在同一个终端内按序运行。先从研究仓库根目录进入 `nvidia-macos-driver-nvk`。每个代码块都应成功结束再继续。`lab` 指向本次专用的新目录，工作结束前请保留。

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

抓取时保留完整历史，合并时按 [reviews.csv](reviews.csv) 的完整提交 ID 取对象。已下载相应历史的读者可以把命令中的 `"$lab/driver.git"` 换成自己的仓库路径，直接从 `python3` 那行开始。研究仓库内的 `fork` 指向较早的 `945ebefc`，不能代替本轮基线。

| 输入 | 固定版本 | 本次检查 |
| --- | --- | --- |
| [HighDelay 基线](https://github.com/HighDelay/nvidia-macos-driver-nvk/tree/1dbd9aabf4a3f08a1ffc90e933be6bad471ecfdf) | `1dbd9aab` | 已包含第一轮 [#84–88 的改动](README.md) |
| [#90](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/90) | `666e2230` | 清理采样片段里不再读取的局部指针写入，编进 Rust 翻译库 |
| [#91](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/91) | `b19cf947` | 在计算任务发出时确认 sRGB 写入视图，检查绑定顺序 |
| [#92](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/92) | `3e665f62` | 最后一行超出完整页时，只中转这一行，检查边界、填充和读回 |
| [#93](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/93) | `78f0045e` | 包含 NIR 长写入序列优化的补丁和测试。默认不启用，详见第 6 节 |

预期的源码树如下。最后一条 `status` 应无输出。

```text
driver: 24 orders, 64 prefixes, 15 subsets, 14 changed paths, tree c389b6846280c4a698c18628f4845d8fa38c71a1
```

[合并脚本](merge_orders.py)用临时 Git 对象记录中间结果。它对比四项改动的 24 种排列，也检查 15 个非空子集内的顺序。64 是去重后的有序前缀数。导出的副本处于分离 HEAD 状态，保留完整父提交关系，没有配置推送远端。这里比对的是文件内容对应的 Git 树，临时提交 ID 不用作版本号。省略 `--export` 时只验证顺序。

## 3 在主机上验证边界与回归

先检查工具链。实测使用 Intel macOS 15.8.4、Apple Clang 17、Python 3.12.16。没有目标显卡也可以到这里做主机检查。请先审阅下载的代码，以下步骤会以当前用户身份运行它。临时目录只隔离文件，不能提供安全沙盒。

```sh
uname -m
sw_vers -productVersion
xcrun --sdk macosx --show-sdk-version
xcrun clang --version
python3 --version
python3 -B "$lab/src/tools/test_surface_host_span.py"
```

最后一条提取实际导入函数，编译带地址和未定义行为检查的 C 测试。应看到两行 `PASS`，覆盖末行与内存边界、NV12/P010 双平面共享导入与同步。它使用模拟输入，无需启动窗口合成器。

取出与实验相同的 [Vulkan 头文件](https://github.com/KhronosGroup/Vulkan-Headers/tree/c46850864f4661461b0f6cb9922c058ffea4915e)。下方第一次调用 [host_replay.py](host_replay.py) 只核对版本与测试清单。

```sh
git init "$lab/headers"
git -C "$lab/headers" fetch --depth=1 https://github.com/KhronosGroup/Vulkan-Headers.git \
    c46850864f4661461b0f6cb9922c058ffea4915e
git -C "$lab/headers" checkout --detach FETCH_HEAD
python3 -B host_replay.py combined "$lab/src" "$lab/headers"
```

确认输出包含 `Combined tree matches` 后，再明确运行主机测试。

```sh
python3 -B host_replay.py combined "$lab/src" "$lab/headers" --run
```

参考结果为 **76 项全部通过、无跳过**，另有两组屏幕旋转相关脚本和 20 项 Wine 组件包测试。脚本会检查源码与头文件目录是否干净，把主目录、临时文件、编译缓存放到本次测试目录。若想只对比 #90 或 #92，请按[单项报告](host-20261228.md)取得各自的 GitHub 合并提交。四项合并后的目录不能拿来冒充单项测试。

## 4 编译独立插件与翻译库

[build_lab.sh](build_lab.sh) 采用原生 x86_64 构建。先确认当前终端实际使用的工具链，首次在可联网的环境里按锁文件下载依赖。已经有相同依赖缓存时可跳过 `cargo fetch`。

```sh
rustc -Vv
cargo -V
cargo fetch --locked --target x86_64-apple-darwin \
    --manifest-path "$lab/src/translator/wrapper/Cargo.toml"
bash build_lab.sh "$lab/src" "$lab/headers/include" "$lab/build"
```

脚本将 macOS 最低部署版本设为 15.0。插件用 `-O2` 和 `NVMTL_RELEASE=1` 编译，Rust 包装层用 `cargo build --release --locked --offline` 构建。第一次构建还会编译 SPIR-V Tools，可能有几分钟没有新输出。可在 `bash` 前设置 `CARGO_BUILD_JOBS=3` 限制并行任务数量。

| 产物 | 检查重点 |
| --- | --- |
| `build/compat.diff` | SDK 26.2 缺少 `supportsPlacementSparse` 的属性声明。只在编译用的临时副本中从 `@dynamic` 列表移除这一项。原始代码应保持干净。 |
| `NVMTLDriver` | Metal 到 Vulkan 的插件，含 #91 和 #92。两项都改动 `plugin/nvmtl_vk.c`，必须连同变动的管线结构一起重编。 |
| `libnvmtl_translate.dylib` | #90 所在的翻译库。与插件放在同一目录，避免测试误用系统翻译库。 |
| `build/target` | Cargo 中间文件。做两个版本的对照时为每一版指定不同的新构建目录。 |

```sh
bin="$lab/build/NVMTLDriver.bundle/Contents/MacOS"
cat "$lab/build/compat.diff"
file "$bin/NVMTLDriver" "$bin/libnvmtl_translate.dylib"
shasum -a 256 "$bin/NVMTLDriver" "$bin/libnvmtl_translate.dylib"
git -C "$lab/src" status --porcelain
```

两项二进制应为 x86_64，最后一行命令应无输出。哈希用于确认本次执行与构建使用同一文件。工具链和构建路径可能改变产物字节。即使路径里有 `.bundle`，该目录也只有测试所需的部分组件，**请勿复制到系统插件目录**。

### 与上游发行构建的差别

本指南用固定 Vulkan 头文件、本机 SDK 兼容副本和 Rust 1.98.1。固定版本下的[上游用户态工作流](https://github.com/HighDelay/nvidia-macos-driver-nvk/blob/1dbd9aabf4a3f08a1ffc90e933be6bad471ecfdf/build/ci/userland.sh)还会准备 Mesa，使用[工作流指定的 Rust 1.100.1](https://github.com/HighDelay/nvidia-macos-driver-nvk/blob/1dbd9aabf4a3f08a1ffc90e933be6bad471ecfdf/build/ci/common.sh)，并执行额外的构建和签名检查。独立[翻译库脚本](https://github.com/HighDelay/nvidia-macos-driver-nvk/blob/1dbd9aabf4a3f08a1ffc90e933be6bad471ecfdf/build/build_xlate_release.sh)另有默认版本。

需要研究发行流程时请对照[上游开发说明](https://github.com/HighDelay/nvidia-macos-driver-nvk/blob/1dbd9aabf4a3f08a1ffc90e933be6bad471ecfdf/DEVELOPING.md)与[插件脚本](https://github.com/HighDelay/nvidia-macos-driver-nvk/blob/1dbd9aabf4a3f08a1ffc90e933be6bad471ecfdf/build/build_plugin_release.sh)。部分脚本从 Git 提交导出源码，会清理构建子目录。请另选空目录。这里没有执行整套内核链接、签名发布或安装流程。

## 5 用真实显卡检查写入与回读

**只在已有可用 HighDelay 环境的测试机上执行。** 保存工作后再测。程序会向真实 GPU 提交任务，驱动故障可能导致显示卡死。无法访问 NVAccel、缺少下列组件或机器近期有黑屏时，可停在第 4 步。不要为了跑测试调整系统安全策略。

[probe_lab.sh](probe_lab.sh) 使用系统中已经安装并可信的两组组件。

- 在 `/Library/GPUBundles/NVMTLDriver.bundle/Contents/MacOS` 下取 `nvmtl-air-dis` 和 `air-runtime` 中的 LLVM、zstd 动态库。只复制到新的测试目录，检查三个文件的签名。签名检查不判断发布者是否可信。
- 使用 `/Library/GPUBundles/nvmtl/libvulkan_nouveau.dylib` 作为 NVK 库。测试脚本会核对日志中的实际加载路径。发行插件会限制自定义 ICD 路径，给环境变量赋值后仍需核对结果。

```sh
bash probe_lab.sh "$lab/src" "$lab/headers/include" "$lab/build"
```

脚本在 `build/probes.XXXXXXXX` 下创建私有目录，四项探针全部编译好再逐项运行。每项都启动单独的进程，检查实际加载的插件、翻译库与 NVK 路径。结果保存在该目录的 `summary.txt`、`SHA256SUMS`、各项的 `.out`、`.err`、`.exit`、`.build.log` 和 `.driver.log` 中。错误发生后停止，避免把未执行项算作成功。

| 探针 | 变量 | 通过条件 |
| --- | --- | --- |
| `test_compute_srgb_view` | RGBA 和 BGRA，分别先绑定管线或纹理 | 4 组均为 0 个通道不匹配 |
| `test_surface_srgb_storage` | IOSurface 与 sRGB 计算写入，含不同存储方式、行填充和连续帧 | 8 组通过，0 失败 |
| `test_unknown_texture_usage_gpu` | 纹理用途是否预先声明、mipmap、纹理视图 | 8 组均为 `errors=0` |
| [surface-tail.m](surface-tail.m) | 同时触发 #91 和 #92，直接、间接各一次 | 两行读回结果均符合下方预期 |

```text
direct pending=1 pages=1 write=0 stray=0 padding=0
indirect pending=1 pages=1 write=0 stray=0 padding=0
```

**如何理解联合测试。** 它新建一张 4267 × 2439 的 BGRA8 sRGB 图，只改右下角 16 × 8 像素。每行有效数据 17,068 字节，行跨度 17,088 字节。按实验的 4,096 字节页计算，最后一个像素结束位置超过完整页范围 812 字节。只搬运末行能避开整图中转。[计算过程](../macOS-NVIDIA-GPU-Lab/upload/README.md)

`pending=1` 表示观察到一个待处理项，`pages=1` 表示主机页对象存在。后三项依次为写入区域通道错误数、非目标区域变化数、行填充与保护区错误数。写入区每通道允许相差 1 级，其他区域逐字节检查。这个探针依赖特定版本的内部字段，只在自身进程内选择 WindowServer 相关分支，不连接系统 WindowServer，也不采集桌面。只有这项探针设置 `NVMTL_NO_SURFACE_SHARE=1`，不要把它设成系统全局变量。

## 6 如何比较版本并报告结果

### 三个需要单独核对的结论

- **翻译器回归。** [#90 的单项测试](host-20261228.md)在基线和候选上用同样的 5 个目标用例，分别通过 3 个和 5 个。[扩大到 56 个用例](rust-90.csv)后为 52 和 54 个通过。扁平数组索引和公开样本计数两项在两边都失败。第 3 步的 76 项不包含这批 Rust 用例。翻译器自身测试使用 `translator/translator`，第 4 步编译的入口是 `translator/wrapper`，两者锁文件不同。
- **页面生命周期。** #92 的主机边界检查通过，额外的 `test_host_pages_lease.py` 仍有 3 个断言在基线和候选两边失败。不要据此宣称所有页面释放问题都解决了。
- **#93 是否生效。** 第 5 步使用已安装的 NVK 库，无法证明新 NIR 优化已启用。要测它，需分别准备默认和带 `NVK_EXTRA_PATCHES=nvk-nir-store-chain` 的 Mesa 构建。对两者的 `mesa/build` 各运行一次 `python3 tools/nir-store-chain/run.py`，需要 `compile_commands.json` 和静态 NIR 库。参见[投稿版本的说明](https://github.com/HighDelay/nvidia-macos-driver-nvk/blob/78f0045e92a3b8600074d4b48d74d5223dfe9501/tools/nir-store-chain/README.md)与[长短写入序列实测](../macOS-NVIDIA-GPU-Lab/compiler.md)。部分短序列变慢，不能用长序列的结果推算游戏帧率。

### 做一次可比较的 A/B 测试

1. **固定输入。** 记录系统、显卡、显示拓扑、物理输出、实际渲染尺寸、刷新率和应用版本。2176 × 1224 HiDPI 在本机对应 4352 × 2448 渲染尺寸，显示器收到的是 2560 × 1440、100 Hz 信号。
2. **每次只改变一项。** 要归因于某个 PR，用同一基线加这一项修改。四项合并树适合验证相互影响。保存两个独立的构建目录、编译器版本、源码树 ID 和实际加载的文件摘要。
3. **先核对正确性。** 保留相同测试输入与断言。私有字段或测试程序本身在旧版不存在时，标注不可直接比较。用写入、未写区域和边界读回查错，再测耗时。
4. **区分计时阶段。** 首帧、缓存命中、固定大小更新和改变窗口大小分开。轮换基线与候选的执行顺序。记录样本数、中位数、长帧和失败次数。上传实验包含编码、提交、等待，不含图像生成和读回。第 5 步只测正确性，不能直接测出首页的速度提升。
5. **检查应用。** 用同一张本地图片、相同预览外框和显示器，对比微信、预览和快速查看。分别记录点击到出现、动画完成与系统计数。100 Hz 每帧预算为 10 ms，不能据此假设应用每秒提交 100 帧。

### 常见问题

| 现象 | 下一步 |
| --- | --- |
| 提交缺失、合并冲突或树 ID 不同 | 核对 [固定输入](reviews.csv) 和完整历史。分支可能已经移动，保留失败信息，不要直接改掉预期值。 |
| `host_replay.py` 报目录不干净 | 用新目录重新导出，测试结果和编译产物放在源码目录之外。单个 PR 的合并引用也可能已更新。 |
| SDK 版本或 `@dynamic` 行不符 | 核对 `xcrun` 实际选择的 SDK 和基线。兼容处理只对这里验证的声明有效。 |
| Cargo 提示离线缺包或锁文件变化 | 核对工具链、`CARGO_HOME`、网络和 `wrapper` 路径，重新按锁文件获取依赖。保留原锁文件。 |
| 找不到 NVAccel、加载路径不同或日志缺失 | 停在构建结果，核对已有驱动与运行库来源。只有输出正确且三条加载路径都匹配才算本轮通过。 |
| 输出正确但桌面仍有停顿 | 保留冷启动和重复操作两组样本，记录窗口像素面积、首次提交和等待。另查[硬件与应用清单](../COMPATIBILITY.md)。 |

### 可直接复制的复测记录

```text
研究仓库提交、驱动源码树、单项或组合
macOS、CPU、GPU、SDK、Clang、Rust、Python
应用版本、主副屏、逻辑尺寸、渲染尺寸、刷新率
测试输入、行跨度、缓存状态、轮换顺序、每组样本数
实际加载的组件版本、主机测试结果、探针计数、未运行项
正确性差异、首帧、后续中位数、长帧、失败次数
能稳定复现的最短操作、已排除条件、仍不确定的原因
```

发布时只分享去除个人信息后的必要结果。构建日志可能含本地目录、设备和运行标识，避免直接公开。确认已保存所需结果后，可在访达中删除第 2 步打印的本次实验目录。Cargo 的共享依赖缓存由 Cargo 另行管理。

[回到兼容性清单](../COMPATIBILITY.md) · [阅读联合实验](integration-20261228.md) · [回到研究首页](../README.md)
