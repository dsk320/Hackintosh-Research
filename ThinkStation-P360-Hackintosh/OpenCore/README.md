# ThinkStation P360 Tower · OpenCore 1.0.9

[下载 P360 生成包及 SHA-256](https://github.com/dsk320/Hackintosh-Research/releases/tag/p360-oc109-r1) · [硬件与 BIOS](HARDWARE.md) · [逐文件清单](manifest.json) · [来源与许可](CREDITS.md) · [English](README.en.md)

适用于研究这台 **i9-12900K、RTX 3080、macOS 15.8.4（24H326）** 工作站的启动配置。取自 2026-12-28 当天 OCSTART 分区里准备下次启动的 EFI。公开前已清空 `SystemSerialNumber`、`MLB`、`SystemUUID`，把 `ROM` 替换为 6 个零字节。

**只用生成成功的 `Local-P360/EFI` 试启动。** `Template` 内身份为空，公开包还需要从上游获取部分文件。只运行生成工具不会安装系统、挂载磁盘、写入 NVRAM 或改写已有 EFI。实际引导可能改变 NVRAM，部分系统安全检查会被放宽。请先在有恢复手段的测试机现场验证。

## 1　先确认适用范围

- 这是参考机的整套引导配置。P360 Tiny、Ultra、其他处理器、其他 BIOS 版本以及 macOS 26 未验证。即使型号相同，也先比对 [40 项 ACPI 补丁、硬件路径、USB 映射与安全配置](HARDWARE.md)。
- **已有正常 EFI 的机器先保留原引导和原身份**。生成新身份只适合新设备首次配置。不要在已经使用 Apple 服务的机器上反复生成并轮换。旧 EFI 不要上传。此工具不读取你原来的 EFI。
- 准备一个单独的空白测试 U 盘、一套能独立启动的原引导、已验证的数据备份、有线键鼠。记下当前固件选项和启动顺序。双系统用户先确认 Windows Boot Manager 能直接启动，备好 BitLocker 恢复密钥并正常关闭物理磁盘虚拟机。不要对有数据的分区执行抹盘或重分区。
- 此包不含 macOS 安装器、Windows 引导、账户、系统驱动安装包或完整蓝牙应用。生成工具需要 Python 3.9 或更高版本，只用标准库。上游提供的工具随附在 `Tools` 目录，未对本套件进行 Apple 公证。先读[来源](CREDITS.md)，核对摘要。系统阻止执行时先核实来源和权限，不要关闭全局安全策略。

## 2　下载、校验和解压

在发布页下载 **P360-OC109-R1.zip** 和 **SHA256SUMS**，放到同一个目录。GitHub 自动生成的 Source code 压缩包是整个研究仓库。以下命令在下载目录运行。

**macOS**

```bash
shasum -a 256 -c SHA256SUMS
unzip -q P360-OC109-R1.zip
cd P360-OC109-R1
python3 --version
```

确认输出 `P360-OC109-R1.zip: OK`。如果系统未安装 Python，可从 [Python 官网](https://www.python.org/downloads/) 安装。请在本地、未启用云同步的空目录操作，保留压缩包里的文件结构，不要在启动分区里运行。

**Windows** 在 PowerShell 中运行以下命令。第一条的输出要与 `SHA256SUMS` 中的 64 位十六进制值相同，确认后再解压。

```powershell
Get-FileHash -Algorithm SHA256 .\\P360-OC109-R1.zip
Expand-Archive -LiteralPath .\\P360-OC109-R1.zip -DestinationPath .
Set-Location .\\P360-OC109-R1
py -3 --version
```

## 3　生成自己的四项身份

在 Mac 上可双击 **Generate.command**，也可以在上一步的目录执行下列第一条命令。默认会自动联网还原组件并生成一份新 EFI。第二条只读复核，第三条可单独核对 OpenCore 配置。

```bash
python3 -I -B prepare.py
python3 -I -B prepare.py --verify Local-P360/EFI
./Tools/ocvalidate Local-P360/EFI/OC/config.plist
```

Windows x64 可双击 **Generate.cmd** 或运行下面两条命令。Linux x86-64 用 macOS 的 Python 命令，独立校验工具为 `Tools/ocvalidate.linux`。Windows 和 Linux 入口随包提供，本次实测在 macOS 上完成。

```powershell
py -3 -I -B -X utf8 prepare.py
py -3 -I -B -X utf8 prepare.py --verify Local-P360/EFI
```

看到 `PASS`、`Ready` 后，使用同级的 **Local-P360/EFI**。核对其中有以下结构，注意 BOOT 和 OC 必须同级。

```text
Local-P360/
└── EFI/
    ├── BOOT/BOOTx64.efi
    └── OC/
        ├── OpenCore.efi
        ├── config.plist
        ├── ACPI/
        ├── Drivers/
        ├── Kexts/
        ├── Resources/
        └── Tools/
```

- 公开包内含 56 个原始路径的文件，另 72 个按 [manifest.json](manifest.json) 从 6 个固定上游 ZIP 中选取。下载量约 14 MB。工具只提取清单内的成员，逐文件核对 SHA-256。通过后才调用与参考机 OpenCore 同构建的 `macserial` 生成 MacPro7,1 序列号和主板序列号，另生成 UUID v4 及本地管理的随机单播 ROM。不会改网卡地址。生成的编号仅写入输出副本，不通过网络提交。
- 脚本在独立暂存目录内检查身份写入前后的配置、文件摘要、所有扩展的 Info.plist 和执行文件、ACPI、UEFI、工具路径，再运行同版本 `ocvalidate`。已有 `Local-P360` 时停止。请保管整份结果，不要提交到 Git、云盘或故障报告。
- 生成工具不保证编号未被实际硬件使用，也不保证 Apple 服务激活。首次评估无需登录 Apple 账户。进一步了解各字段可读 [Dortania 身份说明](https://dortania.github.io/OpenCore-Post-Install/universal/iservices.html)。
- 对已有稳定身份且机型相同的机器，先备份工作副本。如果需要沿用旧身份，只在私有输出副本的 `PlatformInfo → Generic` 中通过 plist 编辑器复制原有四项，ROM 保持 6 字节 Data。手工修改后应单独运行 `ocvalidate` 并对比更改。随包 `--verify` 只适用于工具直接生成、未经编辑的文件。

### 无网机器和只检查模式

- `python3 -I -B prepare.py --check` 检查模板和上游文件，不生成身份。缺少本地依赖时会联网。
- 在**有网电脑**的全新解压目录运行 `python3 -I -B prepare.py --cache`。校验成功后会生成 `Cache`，没有机器身份。把包含它的整个目录通过自己的介质转移到目标电脑。目标电脑用 `python3 -I -B prepare.py --offline` 完成生成。Windows 把命令开头的 `python3` 换为 `py -3`。
- 若持有完整的脱敏离线包，`Template` 已有 128 个文件，可直接运行 `--offline`。同一份离线包还可运行 `python3 -I -B test_kit.py` 做本地回归。请勿公开含缓存或含生成身份的副本。
- 下载中断或摘要不符时，停止使用该副本。检查访问 GitHub 的网络，或在另一个空目录重新解压并准备缓存。不要切换到未核验的最新版、跳过证书校验或手工禁用缺失的驱动。

## 4　只用独立 U 盘试启动

1. **确认目标盘**。在 macOS 中用磁盘工具的「显示所有设备」检查外置介质的容量、总线和分区。也可运行 `diskutil list external physical`。选择明确可用的测试 U 盘上已准备好的 FAT32 UEFI 启动分区，避免使用系统的 OCSTART、Windows EFI 或数据盘。如果没有合适介质，先依照 [Dortania 安装介质说明](https://dortania.github.io/OpenCore-Install-Guide/installer-guide/) 准备一块可清空的 U 盘。
2. 仅在确认目标确实为外置测试盘后，若其引导分区尚未挂载，可用 `diskutil mount diskNsM`。把 `diskNsM` 换成**刚刚查到的外置分区**，根据命令输出核对实际挂载位置。下文以 `TESTUSB` 为例。分区根已存在 EFI 时请停止，另换空盘，避免访达合并目录。
3. 把 `Local-P360` 内的整个 `EFI` 目录复制到测试分区根目录。不要复制外层 `Local-P360`、`Template` 或整个研究仓库。在 macOS 上可用下列带目标检查的例子。先确认卷名和介质，目录检查本身不能判断你选的是否是 U 盘。

```bash
target="/Volumes/TESTUSB"
if [ -d "$target" ] && [ ! -e "$target/EFI" ] && [ ! -L "$target/EFI" ]; then
    COPYFILE_DISABLE=1 /bin/cp -R Local-P360/EFI "$target/" &&
        python3 -I -B prepare.py --verify "$target/EFI"
else
    echo '请核对测试 U 盘。目标不存在或已有 EFI，本次未复制。'
fi
```

4. 确认根目录为 `EFI/BOOT/BOOTx64.efi` 和 `EFI/OC/config.plist`。不要出现 `EFI/EFI`。复核失败时先排查复制遗漏、额外的 Finder 元数据和磁盘错误，不要在硬盘上执行清理命令。安全弹出测试 U 盘，保存工作并正常关机。
5. 接回测试 U 盘，用联想的一次性启动菜单选择其 UEFI 项，常见按键为 F12，以机器提示为准。第一次**不改变 BIOS 默认启动顺序**。选择器只等 5 秒，请立刻用方向键选择已有的测试 macOS 卷，按 Enter。不要在测试时用 Ctrl+Enter 改默认项。首次验收不要选 Windows、重置 NVRAM 或移除驱动。
6. 测试前后核对 `sw_vers`、`uname -r`、`sysctl -n hw.logicalcpu`、`csrutil status` 和系统信息。查看 `nvram 4D1FDA02-38C7-4A6A-9CC6-4BCCA8B30102:opencore-version` 可辅助确认版本。若同版 EFI 并存，版本号无法单独证明启动来源。依次测试有线输入、网络、显示、USB、存储、关机和冷启动。每项检查标准见[硬件表](HARDWARE.md)。

## 5　系统安装与双启动

已有可用 macOS 时无需重装。全新安装应先核对系统许可和兼容性，使用独立目标盘，参考 Apple 的[下载说明](https://support.apple.com/zh-cn/102662)和[安装介质说明](https://support.apple.com/zh-cn/101578)。介质制作可能抹掉所选 U 盘。建议把安装介质与上面验证过的 OpenCore 引导盘分开。通过测试引导选择安装器，重启时继续从同一测试介质启动并选择目标盘上的安装阶段，完成后选择目标系统卷。禁止误抹共享 Windows 盘或 EFI 分区。Apple 的说明不代表 Apple 支持这台 PC。

通过多次 U 盘启动和正常关机后，再考虑[迁移到硬盘](https://dortania.github.io/OpenCore-Post-Install/universal/oc2hdd.html)。本机采用独立的 OCSTART 分区，**其他机器不需要照搬卷名或分区编号**。在外置介质上保留可启动的旧版和分区完整备份，打开目标盘前再次确认物理盘和路径。优先使用单独、已备份且可测试的 macOS 引导分区。不要合并覆盖 `EFI/Microsoft`、其他系统的 `EFI/BOOT` 或原来的恢复入口。若只能共用分区，先保持 U 盘方式，另行设计多引导。确认 Windows Boot Manager 独立可用后再调整固件顺序。

### RTX 3080 和恢复

- 引导配置保留了显卡参数、NVWebKitFixup 和 IONDRVSupport 排除规则，后者会改变显示初始化。**EFI 不会安装 RC25**。没有匹配的系统驱动时可能黑屏，请预先保留能独立显示和恢复的启动环境。先阅读 [RC25 安装指南](https://github.com/dsk320/nvidia-macos-driver-nvk/blob/dsk-rc25/rc25/INSTALL.md) 和 [恢复指南](https://github.com/dsk320/nvidia-macos-driver-nvk/blob/dsk-rc25/rc25/RECOVERY.md)。该独立驱动包只接受 Intel macOS 15.8.4 构建 24H326。
- 若引导失败，优先用原始独立启动介质或固件菜单恢复。不要反复强制断电。不要把显示器熄屏和整机睡眠当成首次验收项目。参考机曾遇到黑屏，U 盘拔除后仍可能需要按原始备份恢复 NVRAM 设置。
- OpenCore 辅助工具中有两个不同功能。按空格后，`Start once without NVIDIA driver` 用于尝试临时跳过驱动。**Remove NVIDIA driver 会执行移除操作**，不要用它试启动。若未确认恢复路径，优先从已有的恢复介质启动。

## 6　发布前核验

| 范围 | 结果 |
|---|---|
| 源文件一致性 | 128 个路径逐一核对。除四个身份值外，配置保持逐字节一致，另 127 个文件 SHA-256 不变 |
| 引导和补丁 | 7 个 SSDT、40 项 ACPI Patch、3 项 Kernel Patch、2 项启用的 Booter Patch、1 条 Kernel Block、2 个辅助工具菜单入口 |
| 载入状态 | 23 个顶层 kext 条目中 22 个启用，NMHDA 关闭。4 个 UEFI 驱动中 3 个启用，ResetNvramEntry 关闭 |
| 生成测试 | macOS 联网及离线生成、工具版本核对、生成前后 ocvalidate、逐个引用和哈希、重复生成保护及破损输入测试 |
| 尚未验证 | 在另一台电脑上的实际启动、系统安装、睡眠、NVIDIA 恢复工具以及 Windows 和 Linux 版的实际运行 |

若要复核生成包，使用 `--cache` 后运行 `test_kit.py`。工具只写临时测试副本，不打印身份值。只公开错误类别、组件版本和硬件型号，切勿提交生成的配置、固件变量、恢复密钥或整份日志。
