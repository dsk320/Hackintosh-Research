# ThinkStation P360 Tower 硬件核对表

参考机器为 **P360 Tower、Core i9-12900K、RTX 3080、Intel macOS 15.8.4（24H326）**。表中的开关来自这份 EFI，实机结果来自同一工作站不同阶段的记录。配置通过静态检查，仍需用独立介质验证目标机器能否启动。P360 Tiny、Ultra、其他处理器及不同主板固件均未验证。

> **先看两处容易忽略的风险。** 这份配置针对 24 个逻辑处理器修改了 ACPI 处理器枚举，并请求放宽多项 macOS 安全限制。仅更换序列号不能解决主板或 CPU 差异。不能接受这些设置、无法现场恢复或需要保证睡眠可靠时，请先停在离线核对阶段。

## 启动前的硬件和固件核对

| 项目 | 参考配置与核对方法 |
| --- | --- |
| CPU 和 ACPI | 记录 CPU 型号、超线程、性能核与能效核状态、固件版本和实际逻辑处理器数。40 项 ACPI 补丁针对参考机 MADT 未启用的 PR24 至 PR63。若本机对应编号在用、命名不同或不清楚，请先比对本机的 DSDT 与 MADT。即使逻辑处理器数相同也应核对。 |
| 引导和 BIOS | 用固件的一次性 UEFI 菜单选择单独的测试 U 盘，保留原始启动顺序与可用的 Windows Boot Manager。先记录 BIOS 原值。没有完整的参考机 BIOS 导出，不建议直接套用其他机型的固件参数。 |
| 存储和 Windows | 记录原有 SATA、VMD 或 RAID 设置，避免为测试而切换存储模式。先正常关闭访问实体磁盘的虚拟机，断开对数据盘的直通。若启用了 BitLocker，先确认能在这台电脑以外取得[恢复密钥](https://support.microsoft.com/en-us/windows/security/encryption/find-your-bitlocker-recovery-key)。不要清除 TPM、重置 NVRAM 或覆盖 Microsoft 引导目录。 |
| 显卡和输出 | 先单屏接独立显卡。参考机为核显 PCI 路径设置了 `disable-gpu`，没有测试主板视频口。EFI 含 NVIDIA 启动参数和 NVWebKitFixup，完整 Metal 驱动需另行安装。先阅读 [RC25 安装范围与恢复要求](https://github.com/dsk320/nvidia-macos-driver-nvk/blob/dsk-rc25/rc25/INSTALL.md)。 |
| PCIe 和虚拟化 | 记录 Above 4G、Resizable BAR、VT-d、CFG Lock 的实际状态。配置使用 `ResizeAppleGpuBars=0`、`ResizeGpuBars=-1`、`DisableIoMapper=true`、`AppleXcpmCfgLock=true`。仅凭这些值无法推断 BIOS 开关。先保留原值并检查设备分配，尤其是双系统机器。 |
| 键鼠与 USB | 首次测试准备有线键鼠，避免唯一的输入设备依赖蓝牙。前面四个 USB-A 和一个 USB-C 各保留 HS 与 SS 通路，后面四个 USB-A 只保留 HS，内部读卡器再用一个 HS，共 15 个逻辑口。鼠标枚举不能验证高速传输。用高速存储设备和合适的线缆测前置口，Type-C 两个方向都要试。[端口表与实测方法](https://github.com/dsk320/Hackintosh-Research/blob/main/ThinkStation-P360-Hackintosh/usb.md) |

## 安全边界与恢复入口

- OpenCore 配置为 `SecureBootModel=Disabled`、`Vault=Optional`、`DmgLoading=Signed`。Apple 安全启动模型和主板 UEFI Secure Boot 分属两套机制。若固件拒绝引导测试介质，先检查签名、信任链和原系统恢复条件，勿删除固件密钥。参见 [OpenCore 配置文档](https://github.com/acidanthera/OpenCorePkg/blob/master/Docs/Configuration.pdf)。
- `csr-active-config` 为字节 `43 0A 00 00`（小端 `0xA43`）。依据 [XNU 的 CSR 标志定义](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/sys/csr.h)，该掩码请求放宽对内核扩展、文件系统、NVRAM 和已认证根卷的部分限制。配置也启用了 AMFIPass，含放宽 AMFI 检查的启动参数和 `ipc_control_port_options=0`。具体生效情况受系统版本与已有 NVRAM 影响。进入系统后可用 `csrutil status` 和 `csrutil authenticated-root status` 查看对应状态，这两项无法验证 AMFI 状态。
- 从 U 盘测试也可能改动机器的 NVRAM。拔下 U 盘不会自动撤销所有变化。保留原引导介质和原始安全配置，勿在测试环境处理敏感数据。
- 选择器显示 5 秒，辅助项默认隐藏。按空格后可见两个调用同一份 NullMothSafe 工具的入口。**Start once without NVIDIA driver** 用于尝试单次跳过驱动，**Remove NVIDIA driver** 用于移除驱动。不要把后者当作试启动项。两条恢复途径均须在目标系统上验证，另备可启动恢复介质。ResetNvramEntry 文件存在，但此配置没有启用它。

## 驱动、补丁和使用限制

| 项目 | 这份 EFI 做了什么 | 换机后如何验收 |
| --- | --- | --- |
| CPU 拓扑 | CpuTopologyRebuild 2.0.2 默认模式，启用 CPUID 仿真、ProvideCurrentCpuInfo 及三组按内核版本划分的超线程补丁。Darwin 24 对应其中一组。 | 核对物理核、逻辑核与满载稳定性。暂时无法量化性能提升。 |
| USB 与网卡 | USBToolBox 配合 UTBMap，XhciPortLimit 关闭。保留 IntelLucy 和 IntelMausiEthernet。本机 RP13 对应的设备设置了 `pci-supports-link-change`。 | 检查 PCI 路径和设备树，核对实际联网接口、默认路由、传输和可弹出标记。不要把 RP13 路径套用到其他主板。 |
| 外置 USB 设备 | P360ATSWatch 和 P360AICBus 含专用 USB 匹配条件，后者还限制设备位置。另有 P360AICCheck 和 BlueToolFixup。 | 首测可拔除非必需 USB 设备。换端口可能不匹配，不能据此认定原生蓝牙、音频、无线网络或唤醒重连可用。 |
| 光驱和机械盘 | P360DVDOff 针对本机 PRT5 上特定 PLDS DVD-RW DA8AESH、XL6M 固件及设备类型。机械盘在本机 PRT4。 | 核对每个实际端口和设备。Mac 的数据卷不自动挂载策略及 Parallels 直通设置由系统和虚拟机另行管理。[存储记录](https://github.com/dsk320/Hackintosh-Research/blob/main/ThinkStation-P360-Hackintosh/storage.md) |
| 音频 | AppleALC 已启用，布局号 98。NMHDA 文件保留，加载项关闭。 | 分别验证前后插孔、输出设备和内置扬声器。参考机在 macOS 下机箱扬声器仍无声。 |
| 风扇和温度 | SSDT-P360FAN 与 P360FanMonitor 用于读取监测数据，保留原厂自动温控。 | 曾匹配驱动但四路均未取得有效转速。读数缺失不能据此认定风扇停转。 |
| 显示与睡眠 | 参考机曾在高分辨率切换、熄屏恢复和整机唤醒时黑屏。 | 先测普通显示模式和正常关机，再测 HiDPI 与多屏。确认有恢复手段并保存工作之前，不做睡眠或反复热插拔测试。 |

P360ATSWatch、P360AICCheck、P360AICBus、P360DVDOff、P360FanMonitor 五项只在配置中对 **x86_64 Darwin 24.6.0** 开放。可用 `uname -r` 检查内核版本。其他版本即使成功进入选择器，也不能证明这些驱动会加载。不要为消除版本提示直接放宽内核范围。

首次验收建议逐项记录固件版本、启动介质、系统构建、设备匹配、可用端口、显示、磁盘状态和正常关机结果。公开记录前请移除设备身份、磁盘标识、网络地址、账户路径及恢复密钥。更多历史记录见[整机兼容性清单](https://github.com/dsk320/Hackintosh-Research/blob/main/COMPATIBILITY.md)。
