# ThinkStation P360 兼容性清单

[研究首页](README.md) · [English](COMPATIBILITY.en.md) · [复现实验](nvidia-macos-driver-nvk/REPRODUCE.md)

**2026 年 12 月 16–28 日**　ThinkStation P360 Tower，Core i9-12900K，GeForce RTX 3080，Intel macOS 15.8.4，HighDelay NVK 分支。主屏输出 2560 × 1440、100 Hz。本表汇总同一台机器在不同阶段的记录。[RC2 至 RC25](macOS-NVIDIA-GPU-Lab/history.md) 是本机实验编号，部分版本仅在独立进程中测试。

[引导](#整机与引导) · [显示器](#显示与双屏) · [图形](#图形与桌面) · [UE 和 Rider](#unreal-engine-与-rider) · [虚拟机与存储](#虚拟机与存储) · [模拟器与媒体](#模拟器与媒体) · [睡眠](#熄屏与唤醒) · [复测](#如何核对自己的结果)

**40 项记录**　实机正常 7 项 · 有条件 20 项 · 存在问题 9 项 · 未验证 4 项。各项覆盖的测试范围不同，不能用数量推算整机通过率。

| 状态 | 判定范围 |
| --- | --- |
| **实机正常** | 在列出的配置和测试场景中观察到预期结果。 |
| **有条件** | 依赖特定配置或补丁，或只完成了局部验证。 |
| **存在问题** | 记录过可见异常、失败或明显停顿，仍缺少充分的修复证据。 |
| **未验证** | 缺少对应的实机结果或有效对照，不能判断。 |

> **使用前先看两处风险。** [熄屏与睡眠](#熄屏与唤醒)都曾出现黑屏。使用 [PD26 实体盘](#虚拟机与存储)时，暂停虚拟机仍可能占用磁盘。切换到实体 Windows 前，先正常关闭客体系统。

## 整机与引导

| 项目 | 状态 | 本机记录与核对方法 |
| --- | --- | --- |
| [OpenCore 启动](ThinkStation-P360-Hackintosh/README.md) | 实机正常 | 从独立 OCSTART 分区启动 macOS。核对固件实际选择和本次已加载配置，磁盘上的新文件可能还未生效。 |
| [混合核心调度](ThinkStation-P360-Hackintosh/README.md) | 有条件 | B 方案采用 CpuTopologyRebuild 2.0.2 默认模式。缺少同温度、同电源策略的性能对照。 |
| [Intel 核显加速](ThinkStation-P360-Hackintosh/README.md) | 未验证 | 本轮图形数据来自 RTX 3080，未单测核显。 |
| [USB 端口分配](ThinkStation-P360-Hackintosh/usb.md) | 有条件 | 15 个逻辑端口。前置 4 个 A 口和 1 个 C 口各配两条通路，后置 4 个 A 口保留 USB 2.0，内部留给读卡器。用[检查器](ThinkStation-P360-Hackintosh/check_map.py)核对映射。 |
| [前置高速传输](ThinkStation-P360-Hackintosh/usb.md) | 未验证 | 鼠标逐口测试只覆盖 USB 2.0。需用高速存储设备和匹配线缆逐口核对协商速率，Type-C 正反各测一次。 |
| [PCIe 网卡识别](ThinkStation-P360-Hackintosh/README.md) | 有条件 | 只调整本机 RP13 设备的链路变化属性。分开检查驱动绑定、可弹出标记、默认路由和收发。未接线网卡缺少吞吐量数据。 |
| [机箱扬声器](ThinkStation-P360-Hackintosh/README.md) | 存在问题 | 实体 Windows 能响。macOS 解除静音后仍无声，未确定引脚、布局或功放控制中的哪一步出错。 |
| [风扇转速](ThinkStation-P360-Hackintosh/README.md) | 存在问题 | 只读驱动已匹配，75 秒内查询 31 次，四路均无有效 RPM。温度读数不能代替转速，保留原厂温控。 |

## 显示与双屏

| 项目 | 状态 | 本机记录与核对方法 |
| --- | --- | --- |
| [主屏原生模式](ThinkStation-P360-Hackintosh/display.md) | 实机正常 | 2560 × 1440、100 Hz。用[只读脚本](ThinkStation-P360-Hackintosh/display_modes.swift)查当前逻辑尺寸、渲染尺寸和刷新率。返回 0 Hz 时无法判定。 |
| [HiDPI 模式](ThinkStation-P360-Hackintosh/display.md) | 有条件 | 重新连接后列出 2048 × 1152、2176 × 1224、2304 × 1296 三档 100 Hz。2176 档实测渲染 4352 × 2448。可选模式不保证应用每秒提交 100 帧。 |
| [指针与点击位置](ThinkStation-P360-Hackintosh/display.md) | 实机正常 | 早期补丁重复缩放坐标，箭头只能到左上区域。修正视口换算后，主屏右下角能点击，菜单跟随指针。人工只抽查了部分位置。 |
| [双屏与跨屏](macOS-NVIDIA-GPU-Lab/presentation.md) | 有条件 | 微信预览移到副屏后，重复打开更顺。RC22 拔掉副屏仍能复现主屏卡顿。应在两屏分别固定窗口尺寸和图片，再查跨屏指针热点。 |
| [分辨率热切换](ThinkStation-P360-Hackintosh/display.md) | 存在问题 | 原生与 HiDPI 切换后曾黑屏。保留恢复手段，避免无人值守时反复切换。 |

## 图形与桌面

| 项目 | 状态 | 本机记录与核对方法 |
| --- | --- | --- |
| [Metal 与 GPU 计时](ThinkStation-P360-Hackintosh/display.md) | 有条件 | 启用逐进程统计后，一次 Metal 测试上报约 4.138 ms，与时间戳一致。活动监视器的百分比不能直接换算成整卡峰值算力。 |
| [Safari WebGL](ThinkStation-P360-Hackintosh/display.md) | 有条件 | Safari 18.6 的 Canvas 2D 可读回，WebGL 1/2 丢失上下文。HighDelay 3.4.1-nvk、NVWebKitFixup 0.2.2 配合 Safari 27.3 后，测试页像素读回恢复。 |
| [其他 WebKit 客户端](ThinkStation-P360-Hackintosh/display.md) | 未验证 | 逐个核对客户端使用的运行库，并实际创建 WebGL 上下文、绘制和读回。Safari 的结果只适用于该浏览器。 |
| [窗口拉伸](macOS-NVIDIA-GPU-Lab/history.md) | 存在问题 | RC20 首次拉伸的最长调用由 303.53 降至 195.67 ms。连续拉伸 P95 由 11.78 变为 11.98 ms，仍超过 100 Hz 的 10 ms 帧预算。 |
| [大图上传](macOS-NVIDIA-GPU-Lab/upload/README.md) | 有条件 | 单独移植 RC23 的末行处理后，4267 × 2439 单图更新中位耗时从 51.42 降至 3.16 ms。4352 × 2448 对照几乎不变，另有混合场景出现尖峰。 |
| [微信图片预览](macOS-NVIDIA-GPU-Lab/presentation.md) | 存在问题 | RC25 的 6 次开图都记录到一次至少 10 ms 的全局等待。两张图的体感差异与等待时长不一致。固定外框与缓存条件，分开测窗口出现和动画。 |
| [缓冲区释放](macOS-NVIDIA-GPU-Lab/history.md) | 有条件 | RC3 调整 NoCopy 释放顺序，RC11 的 2,048 次并发检查未见提前或重复回调。长期内存增长仍需持续观察。 |

## Unreal Engine 与 Rider

| 项目 | 状态 | 本机记录与核对方法 |
| --- | --- | --- |
| [UE 5.7.4 启动](UnrealEngine-NVIDIA-macOS/startup.md) | 有条件 | Intel 版直接启动曾触发 NVIDIA 名称断言。另一次在初始化前因端口释放退出，给编辑器加 `-ansimalloc` 后成功启动一次。两种故障要分开排查。 |
| [方向光和动态阴影](UnrealEngine-NVIDIA-macOS/rendering.md) | 实机正常 | Metal SM5、小型 Start 关卡、延迟渲染。方向光修复后同机位从 1.76 到 92.075 FPS，旋转太阳时投影跟随变化。 |
| [纹理类型与行距](UnrealEngine-NVIDIA-macOS/rendering.md) | 有条件 | 368 个绑定中原有的 78 个类型错误归零。三条行距警告仍可复现。检查色卡、高光与投影，另行核对行跨度。 |
| [大型工程与高级特效](UnrealEngine-NVIDIA-macOS/rendering.md) | 未验证 | 上述小关卡测试关闭了 Nanite、Lumen、硬件光追和色调映射，缺少启用后的稳定性和性能数据。 |
| [Unreal-MCP 0.40.1](UnrealEngine-NVIDIA-macOS/mcp.md) | 实机正常 | 识别 31 个工具，读取 Start 关卡和 15 个场景对象。换工程时先用只读查询核对地图名和对象数。 |
| [Rider 按钮绘制](nvidia-macos-driver-nvk/README.md) | 有条件 | RC2 纳入 Java2D 遮罩调整。#88 只修正特定不透明遮罩的采样位置。复查时固定运行时版本与缩放档，观察圆角和按钮内部是否还有分段缺口。 |

## 虚拟机与存储

[本轮 PD 26.5.0 的配置](ThinkStation-P360-Hackintosh/storage.md)为 12 个虚拟处理器、32 GB 内存、自动显存、垂直同步开启。宿主使用 2048 × 1152 HiDPI、100 Hz。

| 项目 | 状态 | 本机记录与核对方法 |
| --- | --- | --- |
| [PD26 启动与 3D](ThinkStation-P360-Hackintosh/storage.md) | 有条件 | 旧配置曾在图形提交时崩溃，独占光驱也曾卡住。更新兼容代码后，先以最高 3D 档进入无盘 UEFI，再启动实体 Windows。 |
| [Direct3D 11](ThinkStation-P360-Hackintosh/storage.md) | 实机正常 | 禁用软件回退，功能级别 11_0。登录前后均通过 8 × 8 RGBA8 清除、复制和逐像素读回。 |
| [窗口与全屏刷新](ThinkStation-P360-Hackintosh/storage.md) | 有条件 | 客体窗口和全屏均报告 100 Hz。384 × 84 测试窗在全屏桌面中约 99.1 FPS，未覆盖游戏或整个桌面的持续帧率。 |
| [NTFS 数据盘](ThinkStation-P360-Hackintosh/storage.md) | 有条件 | 实体 Windows 和 PD26 使用同一块 D 盘。macOS 对该卷禁用自动挂载。核对实际持有者，虚拟机占用期间不要在 Mac 强行挂载。 |
| [SATA 光驱](ThinkStation-P360-Hackintosh/storage.md) | 存在问题 | 曾约每秒中止一次命令。macOS 的局部匹配规则只经离线检查，仍需冷启动后复查。PD26 光驱直通和实体 Windows 读盘均未验证。 |

## 模拟器与媒体

Xcode 26.3、26.3 版模拟器运行时。两台模拟设备均报告最高 60 Hz，主屏设为 100 Hz。

| 项目 | 状态 | 本机记录与核对方法 |
| --- | --- | --- |
| [iPad mini 列表](macOS-NVIDIA-GPU-Lab/simulator/README.md) | 实机正常 | 16 秒内得到 960 次刷新回调，另测帧号连续 840 帧。结论只覆盖模拟器内的测试画面。 |
| [iPhone 16e 壁纸](macOS-NVIDIA-GPU-Lab/simulator/README.md) | 有条件 | RC5 后仍见黑底。RC12 首次启动约第 111 秒确认出现彩色壁纸，保留缓存后约第 24 秒已出现。两次观察无法确定根因或精确加载耗时。 |
| [取帧缓冲等待](macOS-NVIDIA-GPU-Lab/simulator/README.md) | 存在问题 | RC13 的 HiDPI 样本有 13 次间隔超过 25 ms，其中 10 次取缓冲超过一帧。RC14 只验证了独立表面路径，缺少同条件整程复测。 |
| [ASTC 解码](macOS-NVIDIA-GPU-Lab/simulator/README.md) | 有条件 | 14 例浮点回读与 CPU 模型相同。12 个非纯色块中，和 Arm 8 位参考严格对照时仍有 57 个通道相差 1 级。 |
| [sRGB 计算写入](nvidia-macos-driver-nvk/integration-20261228.md) | 有条件 | #91 组合测试中，直接和间接调度均通过右下角局部写入、未写区及行尾检查。范围限于所测二维纹理和视图。 |
| [AV1 并发解码](macOS-NVIDIA-GPU-Lab/video/README.md) | 有条件 | 独立加载修复库，8 位与 10 位共测 16 组，每组并行运行两个会话，256 帧均与 FFmpeg 参考相符。同一解码器的并发调用仍需调用方协调。 |
| [AV1 与 VP9 错误恢复](nvidia-macos-driver-nvk/integration-20261228.md) | 有条件 | 13 次人为触发资源不足后，描述符计数均恢复。5 组恢复测试共比对 48 帧，含扩容前的 8 帧及重试后的 40 帧，全部匹配。浏览器长时间播放需另测。 |

## 熄屏与唤醒

| 项目 | 状态 | 本机记录与核对方法 |
| --- | --- | --- |
| [显示器重新亮屏](macOS-NVIDIA-GPU-Lab/history.md) | 存在问题 | 熄屏后曾无法恢复画面。W1 检查显示音频连接，W2 仅在已成功唤醒且时序唯一匹配时重新确认模式编号。 |
| [整机睡眠恢复](ThinkStation-P360-Hackintosh/README.md) | 存在问题 | 曾黑屏并需要强制关机。SATA 控制器也记录过电源切换失败，现有证据无法锁定单一原因。关闭自动熄屏只能减少触发机会。 |

复测前先保存工作、正常关闭使用实体盘的虚拟机，准备独立恢复介质。分别记录显示器是否熄屏、主机是否进入睡眠以及恢复后能否操作。出现黑屏或存储告警后，先检查磁盘状态，避免连续强制断电。

## 如何核对自己的结果

1. 记录系统版本、显卡、主副屏模式、应用版本和缓存状态。分别确认应用与合成器实际加载的驱动，再比较版本。
2. 在仓库根目录运行 `python3 -B verify.py` 可以离线复核归档数据。硬件功能和应用体验仍需在目标机器上测量。
3. [查看分项实验](macOS-NVIDIA-GPU-Lab/README.md) · [核对补丁来源](nvidia-macos-driver-nvk/README.md) · [复现步骤](nvidia-macos-driver-nvk/REPRODUCE.md)
