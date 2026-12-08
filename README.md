# BBK9288S / 听说王600 固件

**0.2.0-alpha.15 · 预发布测试版**。同一个 KNL 内核通过已采集的引导器指纹选择机型：匹配听说王600时启用三级背光、SD B盘和USB双LUN；其余情况走9288S兼容路径。机型识别范围见 [MODEL_SELECTION.md](MODEL_SELECTION.md)。

alpha.15修正了资源管理启动入口：alpha.14误接到了相邻的“时间设置”记录，点击“资源管理”仍进入旧界面。本版改为正确入口并恢复原生时间设置。

内置资源管理支持新建文件夹/空文件、复制、剪切、粘贴、改名、递归删除、多选、搜索、排序、属性及A/B切换，系统目录不再单独限制。USB入口提供普通磁盘和后台Debug两种模式；PC客户端支持截图、按键、触摸按下/移动/松开、A盘上传/下载，以及无需重启的应用列表刷新。还包含USB供电时暂停自动待机、600关机背光处理和掉电触摸校准记录。

## 下载与使用

从 [alpha.15 Release](https://github.com/HelloClyde/BBK9288S-kernel/releases/tag/v0.2.0-alpha.15) 下载固件BIN、PC客户端、完整ZIP和 `SHA256SUMS.txt`。alpha.14存在上述入口问题；已有alpha.14 PC客户端可继续使用。

核对SHA-256后，按机器现有的内核替换/恢复流程，把唯一的 `kernel-9288s-tsw600-auto-experimental.bin` 命名为 `kernel.bin` 并替换原内核；保留原机备份。它是KNL内核，**不是整机刷机包**，本仓库不提供可代替原机恢复流程的通用烧录步骤。

- 资源管理：从系统工具进入，菜单提供文件操作；使用说明见 [FILE_MANAGER.md](FILE_MANAGER.md)。
- Debug：在系统USB菜单选择Debug，PC客户端连接后点击截图可操作触摸屏，按住移动可拖动。上传EXE到 `A:\系统\程序\` 后，返回机端原生桌面，点“刷新程序列表”；也可勾选上传程序后刷新。详见 [USB_DEBUG.md](USB_DEBUG.md)。
- 600的B盘目前仅支持SDSC、FAT16、512字节扇区、最大2GiB；不支持SDHC/SDXC/FAT32。Debug文件传输目前限A盘。

## 运行截图

以下为QEMU中真实执行原生GUI/ROS的截图；USB控制器和部分底层I/O使用夹具。资源管理列表为空的截图不作为真实磁盘读写证明。

![资源管理菜单，QEMU原生GUI](evidence/manager-actions.png)
![USB模式菜单，QEMU原生GUI](evidence/usb-mode-menu.png)

## 构建

Windows需要Python 3.11+、Git、GitHub CLI和MinGW GCC。固定的原厂输入、原生ABI工具链和QEMU由本仓库依赖Release提供，哈希见 [dependencies.lock.json](dependencies.lock.json)。这是内核二进制补丁工程，不需要BDA应用SDK子模块。

```powershell
git clone https://github.com/HelloClyde/BBK9288S-kernel.git
cd BBK9288S-kernel
gh auth login
python tools/bootstrap.py
python -m pip install -r debugger/requirements-build.txt
python firmware-600/tools/build_sd_candidate.py
```

产物位于 `firmware-600/build/sd-usb-candidate/`。完整测试和打包命令见 [构建说明](docs/BUILDING.md)。main/PR执行构建验证；版本标签在同一runner中构建、验证并发布本次资产，不上传其他工作区内容。

## 验证和范围

当前固件SHA-256：`48c38b76325249ad38c67c11b1fef36dc92ba731d4f8383cb0a321afaf8953b2`，Debug image_id：`0xcd31fcaf`。

本地已通过147项主机测试、C33原生FAT/扫描器组件回归及两种机型分支的GUI/ROS检查，并从已打包源码重建出相同内核。**alpha.15尚未真机验收**。完整启动夹具中的A盘未就绪、触摸触发停止后混用物理触笔的未验收路径，以及旧版本真机证据的范围见 [验证说明](docs/VALIDATION.md)。Actions运行结果以对应版本实际工作流为准。

## 依赖与权利

- 应用开发SDK：[BBK9288S-sdk](https://github.com/HelloClyde/BBK9288S-sdk)。
- Debug源码参考自有 [BBK9288-debug](https://github.com/HelloClyde/BBK9288-debug)，固定提交和派生代码许可见 [NOTICE.md](NOTICE.md)。
- 原厂系统版权归BBK/EPSON等权利人；LLVM、QEMU及第三方运行库保留各自许可。自有补丁源码采用Apache-2.0，Debug派生部分采用GPL-3.0-only。具体范围见 [LICENSE](LICENSE) 和 [NOTICE.md](NOTICE.md)。
- 本仓库不含NAND、个人存档或原机应用集合。固定外部二进制依赖不等同于外部工具链本身已实现源码逐字节重建。
