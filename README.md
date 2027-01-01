# BBK 9288S C 固件项目

以已验证 R8 版本为基础的本地独立工程。系统代码位于 src/，按 12 个一级模块组织，共 599 个 C 文件和 488 个头文件。底层 CPU、中断和硬件操作保留必要的内联汇编。

本工程使用 C 源码、资源数据的 C 声明和内联汇编全量编译，生成带 KNL 头的 kernel.bin。构建不需要原厂 BIN、原 NAND、模拟器、外部 SDK 或预编译 .o。资源数据和 Windows 工具链已放在本地目录内。

## 系统截图

以下为 R8 C 版在模拟器中的实际运行截图，原始分辨率为 160 × 240。[截图来源](docs/screenshots/SOURCE.md)

| 系统工具 | 资源管理 | 时间设置 |
| :---: | :---: | :---: |
| <img src="docs/screenshots/tools.png" alt="系统工具，模拟器截图" width="160" height="240"> | <img src="docs/screenshots/inside-resources.png" alt="资源管理，模拟器截图" width="160" height="240"> | <img src="docs/screenshots/inside-time.png" alt="时间设置，模拟器截图" width="160" height="240"> |

| 系统设置 | USB 磁盘模式 | 桌面分类 |
| :---: | :---: | :---: |
| <img src="docs/screenshots/inside-settings.png" alt="系统设置，模拟器截图" width="160" height="240"> | <img src="docs/screenshots/inside-usb-1.png" alt="USB 磁盘模式，模拟器截图" width="160" height="240"> | <img src="docs/screenshots/home.png" alt="桌面分类，模拟器截图" width="160" height="240"> |

```powershell
# Windows，安装 Python 3.11 或更高版本后，在项目根目录运行
python -B build.py --verify-baseline
# 也可使用 PowerShell
.\build.ps1 -VerifyBaseline
```

默认输出 build/system-linked/kernel.bin 和 build/system-moved/kernel.bin，同时保留 ELF、链接映射和 BUILD-RESULT.json。移址布局用于检查重定位，两种布局均面向 9288S。默认 build 已存在时自动创建带时间的 build-* 目录。也可通过 --out 指定新目录。修改源码后使用 python -B build.py --out build-dev，不加 --verify-baseline，便可允许固件字节改变。

## CI 与自动发布

[build-release.yml](.github/workflows/build-release.yml) 在 Windows runner 上运行。CI 先由 tools/bootstrap.py 下载并校验 dependencies.lock.json 锁定的 C33 工具链和私有资源包，再执行带 --verify-baseline 的全量编译，最后打包并发布。

- 推送到 v1.4 分支或手动运行 workflow：自动创建 v1.4-build-<运行编号> 预发布，并附上本轮的 kernel.bin、移址布局镜像、ZIP 包、校验和与构建凭据。
- 推送 v1.4 的版本标签（v*）：以该标签创建正式 Release 并上传同一组产物。
- Pull request：只构建和校验，不发布 Release。

编译、打包和发布在同一个 Windows job 内完成，不占用 Actions artifact 存储。Release 中的 kernel.bin 是主布局 build/system-linked/kernel.bin，kernel-system-moved.bin 是移址布局 build/system-moved/kernel.bin。两者均逐字节匹配锁定的 R8 基线。CI 不依赖本机路径，资源包只从 GitHub Release 下载。

| 目录 | 用途 |
| --- | --- |
| [src/](src/README.md) | 分模块的可修改系统实现与头文件 |
| profiles/、abi/ | 原厂地址、接口和类型约定 |
| tools/ | 编译、链接、数据声明检查和源码索引 |
| resources/ | 8 个数据 C 单元、声明表、链接布局及固件头等必要输入 |
| vendor/ | 固定 C33 工具链及 pyelftools，支持离线编译 |
| docs/ | 本地构建验证、源码来源和已知差异 |
| build/ | 本目录实际编译得到的两种固件及构建记录 |

共编译 608 个 C 单元，包括 599 个项目单元、8 个数据单元和 1 个生成单元。所有目标文件在本次构建中重新生成。构建脚本本身使用 Python，编译产物为 S1C33 原生固件。

[完整源码仓库](https://github.com/HelloClyde/BBK9288S-kernel/tree/original-firmware-c) · [源码来源与本地差异](docs/SOURCE.md) · [构建验证](docs/BUILD.md) · [已知差异](docs/DIFFERENCES.csv)

本地工程的原版对照共 256 组，244 组通过、12 组有记录差异。本轮仅有模拟器验收，尚无真机刷写验收。此前 XP 界面、USB Debug 和 V600 适配扩展不包含在本工程中。资源与第三方依赖的许可范围见 [NOTICE.md](NOTICE.md)。
