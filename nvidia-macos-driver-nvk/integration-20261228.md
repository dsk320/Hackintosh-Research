# 六项投稿一起使用时会怎样

**2026-12-28 · ThinkStation P360 · Intel macOS 15.8.4 · RTX 3080**

这轮测试回答两个问题。补丁顺序会不会改变最终代码？改动放到同一份构建里，运行结果还能否对得上？先在各自上游验证源码树，再分别构建驱动插件和视频库。没有把临时提交推到上游，也没有替换正在使用的系统文件。

## 第三次 GitHub 检查

| 投稿 | GitHub 记录 | 可以得出的结论 |
| --- | --- | --- |
| [HighDelay #90](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/90) | [第 3 次 host](https://github.com/HighDelay/nvidia-macos-driver-nvk/actions/runs/51765609336/job/161445663706) | 工作流显示失败。GitHub 未能分配托管执行器，任务取消，执行步骤为 0。没有远端测试结果。 |
| [HighDelay #91](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/91) | [第 1 次](https://github.com/HighDelay/nvidia-macos-driver-nvk/actions/runs/51765635732/attempts/1) | 通过 |
| [HighDelay #92](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/92) | [第 3 次 host](https://github.com/HighDelay/nvidia-macos-driver-nvk/actions/runs/51765662094/job/161445879317) | 两次等待后，第三次获得执行器并通过。 |
| [HighDelay #93](https://github.com/HighDelay/nvidia-macos-driver-nvk/pull/93) | [第 2 次](https://github.com/HighDelay/nvidia-macos-driver-nvk/actions/runs/51765691969/attempts/2) | 通过 |
| [mickys/nvenc #5](https://github.com/mickys/nvenc/pull/5) 和 [#6](https://github.com/mickys/nvenc/pull/6) | 两个提交均未返回检查任务 | 下面单列本机验证。 |

前几轮的[单个 PR 对照](host-20261228.md)和这次的组合验证使用不同源码树。#90 的额外 Rust 测试在先前单项对照中仍有 2 项与基线一样失败，#92 的额外页面租约静态检查有 3 项在两边都失败。这些都在上游 76 项清单之外。

## 任意合并顺序能否得到相同源码

| 仓库与固定基线 | 顺序 | 非空子集 | 相对基线变动 | 最终 Git 树 |
| --- | ---: | ---: | ---: | --- |
| HighDelay · `1dbd9aab` | 24 | 15 | 14 个文件 | `c389b6846280c4a698c18628f4845d8fa38c71a1` |
| mickys/nvenc · `90d1d6a2` | 2 | 3 | 3 个文件 | `abdf276303dfc1eddced53cd35c3fa3acd19eb04` |

[复核脚本](merge_orders.py)按 [reviews.csv](reviews.csv) 中的提交 ID 读取 Git 对象。它逐步合并并保留父提交关系，每个不同的有序前缀只计算一次。每个子集的各种顺序都得到同一棵树。这个结论只适用于表里的版本，不能推出今后上游更新也都能直接合并。

在本目录运行。若已有两个包含相应提交和共同历史的本地 Git 仓库，只需把最后两行改成它们的路径，脚本本身不联网。复核使用 Git 2.50.1 和 Python 3。脚本使用临时裸仓库，结束后自动清理，不切换分支。

```sh
root=$(mktemp -d)
git init --bare "$root/driver"
git -C "$root/driver" fetch --no-tags https://github.com/HighDelay/nvidia-macos-driver-nvk.git \
    refs/heads/main:refs/heads/main refs/pull/90/head:refs/heads/p90 \
    refs/pull/91/head:refs/heads/p91 refs/pull/92/head:refs/heads/p92 refs/pull/93/head:refs/heads/p93
git init --bare "$root/video"
git -C "$root/video" fetch --no-tags https://github.com/mickys/nvenc.git \
    refs/heads/main:refs/heads/main refs/pull/5/head:refs/heads/p5 refs/pull/6/head:refs/heads/p6
python3 -B merge_orders.py driver "$root/driver"
python3 -B merge_orders.py video "$root/video"
```

上面的两次 fetch 会留下两个供检查的源码仓库。若上游分支已改写且固定对象不可达，脚本会停止。Git 合并只验证源码内容，不验证二进制兼容性。

## 驱动插件与着色器翻译库

四项合并后，主机测试 **76/76**，原生旋转模式和逐屏缩放属性两组通过，Wine 组件包检查 **20/20**。使用上游工作流固定的 [Vulkan Headers](https://github.com/KhronosGroup/Vulkan-Headers/tree/c46850864f4661461b0f6cb9922c058ffea4915e)。

#91 与 #92 都修改 `plugin/nvmtl_vk.c`。前者处理计算着色器向 sRGB 纹理写入颜色时的格式转换，后者处理上传图像最后一行不足整页的情况。修改的代码行不重叠。#91 还更改了管线结构，验证时重新编译整个插件，避免混用旧对象文件。

另将 #91 的槽位扫描函数单独提取，在 CPU 上运行 139 组输入。每组分别传零初始化的掩码和空指针，共 278 次。覆盖了所有 128 个槽位、越界绑定、截断数据和空输入。AddressSanitizer 与 UndefinedBehaviorSanitizer 未报告异常。这项测试只覆盖扫描逻辑。

### GPU 上的像素结果

| 验证 | 观察 |
| --- | --- |
| sRGB 视图，RGBA 和 BGRA，各测先绑定纹理和先绑定管线 | 直接调度 4 组、间接调度 4 组，通道不匹配数均为 0 |
| 共享表面与线性视图 | 8 组，每组 2 帧，读回无错误 |
| 已知和未知用途，切换 mip 与视图 | 8 组，读回无错误 |
| 合成图上传 | [6 种布局 × 12 帧](../macOS-NVIDIA-GPU-Lab/upload/combo-20261228.csv)，逐行像素、输出保护区和待上传计数通过。把尺寸、布局、更新方式及 CRC32 与[前 4 轮](../macOS-NVIDIA-GPU-Lab/upload/frames.csv)逐帧对照，每轮都匹配 72/72。 |

### 让两项改动处理同一张图

在独立进程创建一张 4267 × 2439 的 BGRA8 sRGB 表面。每行有 17,068 字节有效数据，步长为 17,088 字节。每行首像素的透明度随行号变化，行尾填充及读回缓冲区使用不同的标记值。仅对右下角 **16 × 8** 像素写入已知颜色，覆盖最后一行。写入区每通道允许差 1 级，未写区和保护区要求逐字节一致。

| 调度 | 写入区错误 | 未写区错误 | 填充与边界错误 |
| --- | ---: | ---: | ---: |
| 直接指定线程数 | 0 | 0 | 0 |
| 从缓冲区读取线程组数 | 0 | 0 | 0 |

主测试用独立构建的插件。另用带两处计数输出的临时副本复查，直接、间接两种调度都记录到一次 sRGB 转入、一次写回和一次 17,068 字节的末行拷贝。两版的像素检查都通过。这里只确认代码路径和结果，不能根据日志的先后推断 GPU 的执行时间。

[联合测试源码](surface-tail.m)依赖这次插件里的私有字段。以下命令适用于已配好 HighDelay 环境、能访问 NVAccel 的测试机。只向探针传入自己信任的可执行文件绝对路径。进程设置自己的程序名以选择驱动分支，不读桌面图像，不附加到系统 WindowServer。

```sh
testdir=$(mktemp -d)
xcrun clang -O2 -fobjc-arc -Wall -Wextra -Werror surface-tail.m \
    -framework Foundation -framework Metal -framework IOSurface -framework IOKit \
    -o "$testdir/probe"
NVMTL_PROCESS_ENV=1 NVMTL_NO_SURFACE_SHARE=1 NVMTL_LOG_PATH="$testdir/probe.log" \
    NVMTL_AIRCACHE="$testdir/air" NVMTL_NO_FAILED_AIR=1 NVMTL_SPVCACHE_KEEP_STALE=1 \
    NVMTL_SPVCACHE_OFF=1 NVMTL_REFLCACHE_OFF=1 MESA_SHADER_CACHE_DISABLE=true \
    NVMTL_ICD_LIB="${ICD:?set ICD to the trusted NVK library}" \
    "$testdir/probe" "${PLUGIN:?set PLUGIN to the private NVMTLDriver executable}"
```

**验证边界**　SDK 26.2 缺少 `supportsPlacementSparse` 的声明，编译时仅在临时副本的 `@dynamic` 列表中去掉此项。#90 翻译库使用 Rust 1.98.1 离线构建，锁文件保持一致，已核对测试进程加载路径。#93 随源码合入，属于构建时可选的 NIR 实验。本轮沿用机器现有的 NVK 库，未单独启用并重编 Mesa。有关该实验的性能请看[单独测量](../macOS-NVIDIA-GPU-Lab/compiler.md)。上述结果不能直接推断微信的动画、真实桌面帧率或长期稳定性。

## 视频解码库

#5 清理打开失败时已经分配的资源。#6 把并发 AV1 解码用的临时数据分给各个解码器。两项都涉及解码器的生命周期，尤其要看一次失败会不会影响下一次解码。用合并后的私有库运行[合成视频探针](../macOS-NVIDIA-GPU-Lab/video/)，参数为 `all 8`。

| 场景 | 组数 | 帧数 | 结果 |
| --- | ---: | ---: | --- |
| AV1 两个独立会话并行，8 位与 10 位各 8 组 | 16 | 256 | 32 个会话的输出均与 FFmpeg 参考数据一致 |
| AV1 和 VP9 限制进程可用描述符，再恢复预算重试 | 4 | 32 | 12 次预期失败后，打开的描述符均回到 10 个 |
| VP9 切换分辨率时限制资源，再重试 | 1 | 16 | 1 次预期失败，资源恢复，输出正确 |

[21 组数据](../macOS-NVIDIA-GPU-Lab/video/pair-20261228.csv)合计校对 **304 帧**，没有样本差异。表里的 `-12911` 是测试刻意限制资源触发的状态。若正常播放遇到这个状态，需单独排查，不能直接视为通过。另做的 96 组胶片颗粒数据与基线逐字节一致，384 次并行复算通过。单个解码器的并发调用仍需调用方协调。

在研究仓库根目录运行 `python3 -B verify.py` 可以重算记录中的计数。该命令只读取归档数据，不能替代真实显卡和长时间播放测试。

[返回投稿索引](README.md) · [回到研究主页](../README.md)
