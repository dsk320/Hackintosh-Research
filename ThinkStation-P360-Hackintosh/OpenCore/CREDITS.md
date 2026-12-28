# P360 EFI 的组件、来源与许可

这份社区配置供个人非商业研究。各项目保留原作者的权利和许可。Apple、Lenovo、NVIDIA 以及下列项目均未为此组合提供背书。文件归属请结合 [原始声明与许可](Notices/) 和 [组件清单](manifest.json) 核对。版本号来自参考机上各组件的元数据。下文明确写出比对结果的组件已核对上游文件，其余链接用于追溯项目。

## 引导、工具与主题

- [OpenCorePkg 源码](https://github.com/acidanthera/OpenCorePkg/tree/6d8490d3236ad27d5b39063e0ebb55a79272d7a4) 和 [Dortania 构建包](https://github.com/dortania/build-repo/releases/download/OpenCorePkg-6d8490d/OpenCore-1.0.9-RELEASE.zip)。参考机的 BOOTx64.efi、OpenCore.efi、OpenCanopy、OpenRuntime 和 ResetNvramEntry 都与这个 X64 构建一致。随附的 macserial 和 ocvalidate 三平台工具来自同一构建。见 [OpenCore 许可](Notices/acidanthera-OpenCorePkg.txt) 和 [工具作者声明](Notices/OpenCore-utilities.txt)。
- [OpCore-Simplify](https://github.com/nullmoth/1401/tree/bd8844fa757f21008e3180bcb84007f56fcff33a/upstream/OpCore-Simplify) 的背景资源与参考机的 `Background.icns.disabled` 一致，保持停用。见 [BSD 声明](Notices/OpCore-Simplify.txt)。
- [1401](https://github.com/nullmoth/1401/tree/bd8844fa757f21008e3180bcb84007f56fcff33a/mac/efi-safe) 的 NullMothSafe.efi 与参考机一致。该工具涉及 NVIDIA 驱动的引导恢复，可能修改 NVRAM。见 [1401 许可](Notices/NullMoth-1401.txt)。

## 模板内的扩展

| 组件 | 来源和声明 |
|---|---|
| Lilu 1.7.3、WhateverGreen 1.7.2 | [Lilu](https://github.com/acidanthera/Lilu) · [许可](Notices/acidanthera-Lilu.txt) · [WhateverGreen](https://github.com/acidanthera/WhateverGreen) · [许可](Notices/acidanthera-WhateverGreen.txt) |
| VirtualSMC、SMCProcessor、SMCSuperIO 1.3.9 | [VirtualSMC](https://github.com/acidanthera/VirtualSMC) · [许可](Notices/acidanthera-VirtualSMC.txt) |
| AppleALC 1.9.9 | [AppleALC](https://github.com/acidanthera/AppleALC) · [许可](Notices/acidanthera-AppleALC.txt) |
| RestrictEvents 1.1.7、NVMeFix 1.1.4 | [RestrictEvents](https://github.com/acidanthera/RestrictEvents) · [许可](Notices/acidanthera-RestrictEvents.txt) · [NVMeFix](https://github.com/acidanthera/NVMeFix) · [许可和 Linux 组件声明](Notices/acidanthera-NVMeFix.txt) |
| CpuTopologyRebuild 2.0.2 | [b00t0x](https://github.com/b00t0x/CpuTopologyRebuild/tree/2.0.2) · [许可](Notices/b00t0x-CpuTopologyRebuild.txt) |
| XHCI-unsupported 0.9.2 | [RehabMan](https://github.com/RehabMan/OS-X-USB-Inject-All) 与 [daliansky 分支](https://github.com/daliansky/OS-X-USB-Inject-All/tree/ce55e00966ac90c5e2504fb39b4ecf3fcebab51a) · [GPL-2.0](Notices/RehabMan-OS-X-USB-Inject-All.txt)。完整可编辑文件为扩展内的 Info.plist。参考机版本比上述分支少一项 AppleUSBXHCISPT 800。 |
| NVWebKitFixup 0.2.2 | 已匹配 [HighDelay 3.4.1-nvk](https://github.com/HighDelay/nvidia-macos-driver-nvk/releases/tag/v3.4.1-nvk) 的可选扩展。附 [BSD 许可](Notices/NVWebKitFixup-LICENSE.txt)、[Lilu 声明](Notices/NVWebKitFixup-Lilu-BSD3.txt) 和 [MacKernelSDK 声明](Notices/NVWebKitFixup-MacKernelSDK-APSL-2.0.txt)。 |
| NMHDA 1.0.0 | [NullMoth](https://github.com/nullmoth/nvidia-macos-driver) 与 [HighDelay 版本的源代码](https://github.com/HighDelay/nvidia-macos-driver-nvk/tree/v3.4.1-nvk/kexts/NMHDA)。附 [PolyForm Noncommercial 许可](Notices/HighDelay-PolyForm-Noncommercial-1.0.0.txt) 与 [原项目依赖声明](Notices/HighDelay-NOTICE.txt)。原项目声明中含本 EFI 未包含的组件。 |

Required Notice: Copyright (c) 2026 NullMoth Systems (https://nullmothsystems.com)

## 在使用者电脑上还原的组件

下列六个上游压缩包只需按清单提取指定成员。上游的再分发条件各异，公开模板不内嵌这六份压缩包。生成时按固定摘要校验，升级版本需重新核验。所有这些组件均与参考机上的目标文件核对过。

| 对应组件 | 上游版本和来源 |
|---|---|
| HfsPlus.efi、58 个界面及字体资源 | [Acidanthera OcBinaryData](https://github.com/acidanthera/OcBinaryData/tree/c97da35bc2e0f3905c70a99c9e0ff22435cbf0a7)。HfsPlus.efi 与 OpenCore 构建包内的 OpenHfsPlus.efi 是不同文件。 |
| AMFIPass 1.4.1 | [Dhinak G 的扩展，由 Dortania OCLP 收录](https://github.com/dortania/OpenCore-Legacy-Patcher/tree/5ef1676043139a0c2962d9cf96f5e49da8b2ff95/payloads/Kexts/Acidanthera) |
| USBToolBox 1.2.0 | [USBToolBox/kext](https://github.com/USBToolBox/kext/releases/tag/1.2.0) |
| BlueToolFixup 2.7.2 | [Acidanthera BrcmPatchRAM](https://github.com/acidanthera/BrcmPatchRAM/tree/aef376bb1e7e27cabc61da7edfb1a88fac7f7acc) · [GPL-2.0](Notices/acidanthera-BrcmPatchRAM.txt) |
| IntelLucy 1.1.5，构建 1.1.553 | [Mieze](https://github.com/Mieze/IntelLucy/tree/a13fa3486d262a983b18fe870400a43f808c08fb) · GPL-2.0 |
| IntelMausiEthernet 3.0.3 | [CloverHackyColor 分支](https://github.com/CloverHackyColor/IntelMausiEthernet/tree/d706afee6b61048a5a076b61c3f45fd4ff978a2f)，基于 [Mieze](https://github.com/Mieze/IntelMausiEthernet) 的工作。版权和许可见驱动源文件头。 |

## P360 本机适配

UTBMap 保留本机 USB 映射。P360ATSWatch、P360AICCheck、P360AICBus、P360DVDOff、P360FanMonitor、主板 ACPI 表和 OpenCore 配置来自这台机器。它们依赖具体主板和操作系统，安装前请阅读 [硬件核对表](HARDWARE.md)。本套件只处理 EFI 和生成工具，系统卷上的显卡驱动需另行评估和安装。

发布或转交副本时，请保留各自的版权和许可声明。已填入设备身份的 EFI 只在本机保管。
