# BBK9288S / 听说王600 固件

**0.2.0-alpha.26 · 本地测试版**。同一个 KNL 内核通过已采集的引导器指纹选择机型：匹配听说王600时启用三级背光、SD B盘和USB双LUN；其余情况走9288S兼容路径。机型识别范围见 [MODEL_SELECTION.md](MODEL_SELECTION.md)。

alpha.26重画状态栏：输入、声音、软键盘和背光采用清楚的黑白点阵，按原尺寸逐像素显示；时间统一浅灰底黑字，去掉白色嵌框，保留原厂12／24小时格式。修复背光切换后被旧图标覆盖的重绘，600的三个背光状态分别显示。开始菜单、普通按钮与标题继续使用灰阶XP风格，见 [THEME.md](THEME.md)。

在原 **系统设置** 中扩展电源管理、资源记忆、开机显示和开机音乐；支持USB供电背光常亮、记住目录/排序、预览和定时结束。两份CRC记录轮流保存，上一个有效设置可用于损坏回退。

alpha.17在桌面“工具”分类中新增任务管理：查看应用窗口、后台Debug/音频通道和系统任务状态；支持应用退出请求、音频停止和Debug正常清理，核心系统任务受保护。系统设置的版本信息继续显示完整固件tag和检测型号（`BBK 9288S` / `BBK V600`），GitHub标签构建自动取当前tag。

内置资源管理支持新建文件夹/空文件、复制、剪切、粘贴、改名、递归删除、多选、搜索、排序、属性及A/B切换，系统目录不再单独限制。USB入口提供普通磁盘和后台Debug两种模式；PC客户端支持截图、按键、触摸按下/移动/松开、A盘上传/下载，以及无需重启的应用列表刷新。还包含USB供电时暂停自动待机、600关机背光处理和掉电触摸校准记录。

## 下载与使用

已发布版本仍可从 [alpha.15 Release](https://github.com/HelloClyde/BBK9288S-kernel/releases/tag/v0.2.0-alpha.15) 下载固件BIN、PC客户端、完整ZIP和 `SHA256SUMS.txt`。alpha.14存在上述入口问题；已有alpha.14 PC客户端可继续使用。

核对SHA-256后，按机器现有的内核替换/恢复流程，把唯一的 `kernel-9288s-tsw600-auto-experimental.bin` 命名为 `kernel.bin` 并替换原内核；保留原机备份。它是KNL内核，**不是整机刷机包**，本仓库不提供可代替原机恢复流程的通用烧录步骤。

- 电源/开机设置：系统设置 → 电源管理／资源记忆／开机显示／开机音乐，选择A盘资源后保存；图片/GIF最多160×240，GIF最大1MiB；显示按设置最多10秒，音乐固定3秒。
- 任务管理：桌面工具分类向下滚动，打开新增图标；使用说明见 [TASK_MANAGER.md](TASK_MANAGER.md)。
- 资源管理：从系统工具进入，菜单提供文件操作；使用说明见 [FILE_MANAGER.md](FILE_MANAGER.md)。
- Debug：在系统USB菜单选择Debug，PC客户端连接后点击截图可操作触摸屏，按住移动可拖动。上传EXE到 `A:\系统\程序\` 后，返回机端原生桌面，点“刷新程序列表”；也可勾选上传程序后刷新。详见 [USB_DEBUG.md](USB_DEBUG.md)。
- 600的B盘目前仅支持SDSC、FAT16、512字节扇区、最大2GiB；不支持SDHC/SDXC/FAT32。Debug文件传输目前限A盘。

## 运行截图

以下为QEMU中真实执行原生GUI/ROS的截图；USB控制器和部分底层I/O使用夹具。资源管理列表来自隔离FAT扇区夹具，文件扫描与元数据由原生系统处理；不作为真机NAND／SD验收。

![状态栏三个背光状态，实际截图最近邻放大](evidence/theme-status-preview.png)
![灰阶XP开始菜单，QEMU原生GUI](evidence/theme-start-menu.png)
![原生按钮状态，QEMU原生GUI](evidence/theme-buttons-normal.png)

![原系统设置新增选项，QEMU原生GUI](evidence/settings-menu-native.png)
![开机显示，QEMU原生GUI](evidence/settings-native.png)
![独立开机音乐，QEMU原生GUI](evidence/music-native.png)

![后台任务，QEMU原生GUI](evidence/task-manager-background.png)
![系统任务，QEMU原生GUI](evidence/task-manager-system.png)

![9288S兼容分支版本信息，QEMU原生GUI](evidence/system-info-native.png)
![V600指纹分支版本信息，QEMU原生GUI](evidence/system-info-600.png)

![资源管理列表，QEMU原生GUI](evidence/manager-main.png)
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

产物位于 `firmware-600/build/sd-usb-candidate/`。GitHub标签必须为`v<SemVer>`；打包目录、固件内版本和Release附件使用同一解析结果，完整ZIP内的源码`VERSION`固定为该次有效版本，以支持离线重建。完整测试和打包命令见 [构建说明](docs/BUILDING.md)。main/PR执行构建验证；版本标签在同一runner中构建、验证并发布本次资产，不上传其他工作区内容。

## 验证和范围

当前本地固件SHA-256：`d8e02bb8fbc657978f953bfa140181fc0b72da0659776f738c38dff2a567f5e6`，Debug image_id：`0x92c27ec6`。

本地通过159项主机测试、C33原生FAT/扫描器组件回归及两种机型分支的GUI/ROS检查，验证GIF实际切帧、旧版设置迁移、固定3秒音乐及独立清理，并从完整源码包重建相同内核。**alpha.26尚未真机验收**，真实音乐解码/出声仍待确认；夹具和历史真机证据范围见 [验证说明](docs/VALIDATION.md)。

## 依赖与权利

- 应用开发SDK：[BBK9288S-sdk](https://github.com/HelloClyde/BBK9288S-sdk)。
- Debug源码参考自有 [BBK9288-debug](https://github.com/HelloClyde/BBK9288-debug)，固定提交和派生代码许可见 [NOTICE.md](NOTICE.md)。
- 原厂系统版权归BBK/EPSON等权利人；LLVM、QEMU及第三方运行库保留各自许可。自有补丁源码采用Apache-2.0，Debug派生部分采用GPL-3.0-only。具体范围见 [LICENSE](LICENSE) 和 [NOTICE.md](NOTICE.md)。
- 本仓库不含NAND、个人存档或原机应用集合。固定外部二进制依赖不等同于外部工具链本身已实现源码逐字节重建。
