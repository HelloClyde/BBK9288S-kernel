# BBK 9288S 原厂系统 C 还原

**[R8 原厂行为对照](docs/VALIDATION-R8.md) · 仅供模拟器验证**

本分支还原 9288S 原厂内核、桌面和内置程序。R8 修复了低电量时打开音频、短音频播放、词典列表和 MP3 滑块的行为差异。可从源码构建两种内存布局，并核验四份镜像的 SHA-256。

**请勿刷机。** 构建仍需自备原厂输入，精简镜像仍依赖 3,186 字节的原厂可执行模块。BBK 9288S 和 BBK V600 均未完成本版真机验证。升级分支的 XP 桌面、USB Debug、V600 背光和 SD 扩展未包含在内。

![9288S 原厂桌面，160×240](docs/desktop-recovery.png)

第 126 批模拟器冷启动截图。使用空白易失存储，桌面显示十个分类和底部状态栏，中间没有应用资源。[截图及镜像校验信息](docs/recovery-126.json)

## 查找源码

[中文模块导航](firmware-rebuild/src/README.md)按功能整理了 599 个 C 文件和 488 个头文件。12 个一级目录下共有 52 个存放源码或头文件的目录。要改 USB 界面可从 [apps/usb](firmware-rebuild/src/apps/usb) 开始，控制器与传输逻辑在 [drivers/usb](firmware-rebuild/src/drivers/usb)。

以下查询只需 Python 3.11 或更高版本。在仓库根目录运行，无需原厂镜像。

```powershell
python -B firmware-rebuild/tools/modules.py --check
python -B firmware-rebuild/tools/modules.py --find native_gui_desktop_proc
python -B firmware-rebuild/tools/modules.py --find 0x2036518
```

## 从源码构建

在 Windows 的干净检出中准备 Python 3.11+、pyelftools、S1C33 native ABI 工具链、固定的 QEMU、原厂 KNL 和 [SDK 头文件](https://github.com/HelloClyde/BBK9288S-sdk/tree/38dd15f810dc69e12d754aa4d40480650dc20b5e/vendor/Down_Include)。参考[输入清单](dependencies.lock.json)和[构建说明](docs/BUILDING.md)设置四个环境变量，再从仓库根目录运行。

```powershell
python -B build-recovery.py
```

输出位于 `firmware-rebuild/build/`。对照版在 `system-linked/` 和 `system-moved/`，精简版在 `guest-reduced/` 下对应的布局目录。构建器不会下载原厂文件，也不写入设备。镜像哈希按[R8 公开版记录](docs/recovery-r8.json)锁定。

## 开发入口

- [R8 验证范围和限制](docs/VALIDATION-R8.md)、[用例清单](docs/parity-r8/TEST-CASES.csv)和[已知差异](docs/parity-r8/DIFFERENCES.csv)
- [系统模块与已知入口](docs/MODULE_STATUS.md)和[此前版本的验证记录](docs/VALIDATION.md)
- [实现代码](firmware-rebuild/src)、[地址与 ABI](firmware-rebuild/profiles)和[CPU 入口审计](firmware-rebuild/CPU-INVENTORY.md)
- [独立链接](DIRECT-C.md)、[离线重编](firmware-rebuild/RESOURCE-BUILD.md)和[修改 C 代码后的开发构建](firmware-rebuild/PORTABLE-BUILD.md)
- [来源与许可范围](NOTICE.md)和[自有工具许可证](LICENSE)
