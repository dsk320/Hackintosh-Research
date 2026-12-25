# Intel macOS 下的 UE 5.7.4

在 P360、RTX 3080、macOS 15.8.4 和非官方 NVMTL 后端上，同一个编辑器先后遇到过三种不同现象。查日志时先辨认所处阶段。

| 表现 | 看哪里 | 本次处理 |
| --- | --- | --- |
| 启动即退出，工程日志没更新 | 系统崩溃报告中 GPU 描述复制与 Mach 端口释放 | [按进程切换内存分配器](startup.md) |
| 初始化 Metal 时遇到适配器名断言 | MetalRHI.cpp 第 399 行及实际设备名 | [保留专门的测试入口](startup.md#区分另一个启动失败) |
| 进入编辑器后严重掉帧 | 方向光条件、片元着色器翻译和帧间隔 | [方向光对照和纹理绑定](rendering.md) |

## 可复核的材料

- [launch.py](launch.py) 重建启动条件。默认打印计划，显式加 `--launch` 才调用 macOS。只接受一个现有的本地工程。依赖本机已合法安装并配置的 UE 和可用图形后端。
- [measurements.csv](measurements.csv) 只包含汇总数据。`python3 frames.py --summary measurements.csv` 校验计数、时长和均值是否相容。对自己的逐帧间隔运行 `python3 frames.py --samples intervals.csv`，文件只需要一列，表头 `interval_ms`。
- [mcp.md](mcp.md) 给出连接 Unreal-MCP 后如何验证正确工程。无账号、令牌或本机配置。

本仓库没有分发 Epic 源码、工程资源、引擎或编译好的模块。只在上述设备上有实测记录。该路径并非官方 NVIDIA 支持声明。
