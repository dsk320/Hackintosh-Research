# 两种启动失败怎样区分

## 12 月 24 日 · 工程日志还没写就退出

上次可用的工程日志停在前一天。三份新的系统崩溃报告都出现 `EXC_GUARD`、`GUARD_TYPE_MACH_PORT`、`INVALID_NAME`。从上层初始化向下看，调用路径是以下顺序。

1. 初始化崩溃上下文，询问主显卡名称。
2. Mac 平台 GPU 管理器建立 Intel 版 GPU 描述数组。
3. 复制元素期间进入 `FGPUDescriptorCommon::CopyFrom`。
4. 释放 Mach 端口时进程被终止。

**推断。** 本机安装的 UE 5.7.4 源码中，Intel 描述符的复制构造会调用复制逻辑。`PCIDevice` 在该构造路径上没有先明确设为零，复制逻辑可能把旧内容当成已有设备释放。该解释与栈吻合，未用调试器逐条验证现场变量。赋值给已有对象时仍应正确释放旧句柄，不能直接删除所有释放操作。

### 最小变量对照

保持同一份引擎、同一工程、同一显卡驱动和图形选项，仅给编辑器进程增加 `-ansimalloc`。旧成功日志的分配器为 TBB，本次显示 ANSI。工程启动后在日志中看到 Metal SM5、RTX 3080 和初始关卡，初始化用时约 42.64 秒。地图检测 0 错误、0 警告。两条之前也存在的自动化检查失败和设备名称匹配警告仍在。

这是一次成功启动和随后的连接验证。改变内存复用方式可能绕过未初始化值，不保证每次都绕过，也不能据此指向某个显卡驱动版本。长期内存和帧时间开销尚未做对照。若再次复现，先比较分配器名和崩溃栈，再考虑在有权构建的源码版里验证复制构造时初始化句柄的假设。

可交叉参考 [Epic 社区 Intel Mac 上的相似故障](https://forums.unrealengine.com/t/ue-5-7-4-instantly-crashing-on-egpu-intel-mac-setups/2733583) 与 [NullMoth #384](https://github.com/nullmoth/nvidia-macos-driver/issues/384)。硬件不同，相似栈不证明同一个根因。

## 区分另一个启动失败

UE 的 MetalRHI 在另一条启动路径上会检查适配器名称。本机直接从 Epic 入口进入时命中过 NVIDIA 断言。测试启动器保留适用于本机的 NVK 路径和设备名称环境参数，以及 SM5、禁用硬件光追、关闭 Live Coding 的启动参数。它没有改变硬件能力。只在已验证的 NVMTL 环境中使用，勿将设备名强套到另一张卡。

```sh
python3 launch.py "/path/to/Example.uproject" --device "GeForce RTX 3080"
```

先看输出，确认引擎和工程路径。需要原项目的控制台变量配置时，指定 `--cvars /path/to/Config/NVMTL.ini`。使用 `--allocator default` 可去掉这次的 ANSI 参数。已有编辑器实例要先保存项目并正常退出再做 A/B 对照。脚本不编辑工程配置、驱动、EFI 或全局环境。
