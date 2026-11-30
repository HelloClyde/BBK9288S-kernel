# BBK9288S 新内核：听说王 600 适配

**v0.1.0-alpha.1 / 实验版 / 私有发布**。基于 9288S `0100200608021118`，参考听说王 600 `0100200701202201`，接入背光、SDSC/FAT16 B 盘与 USB 双 LUN。内核输出与先前已测试的 SD+USB 实验版逐字节一致。

## 快速开始

从本仓库 [Releases](../../releases) 下载 `kernel-9288s-tsw600-sd-usb-experimental.bin`、安装说明与校验清单。该文件是 **KNL 内核，非整机刷机包**。按你已使用的内核替换/恢复流程，将它命名为 `kernel.bin` 并替换系统原内核；保留原机内核和系统备份。这里没有已验证的通用刷机工具或一键刷机流程。

背光支持开关；B 盘限普通 SDSC、字节寻址、512 字节扇区、FAT16、最大 2 GiB，支持第一 FAT16 MBR 分区或 superfloppy。**SDHC、SDXC、FAT32 不支持**。USB LUN0 保留 NAND，LUN1 导出整张 SD（含 MBR）。USB 占用时阻止设备端 B 文件访问，弹出/断开后刷新缓存；检测到拔卡或分区布局变化会锁住 B 直到重启。单个 USB READ/WRITE(10) 限 128 扇区/64 KiB。

Windows 干净检出重建需要 Python 3.11+、GitHub CLI 与本私有仓库读取权限：

```powershell
git clone https://github.com/HelloClyde/BBK9288S-kernel.git
cd BBK9288S-kernel
python tools/bootstrap.py
python firmware-600/tools/build_sd_candidate.py
python -m unittest discover -s firmware-600/tests -v
python firmware-600/tools/test_sd_candidate_qemu.py
python firmware-600/tools/test_usb_candidate_qemu.py
python firmware-600/tools/verify_backlight_qemu.py --qemu .deps/qemu/qemu-system-s1c33.exe --kernel firmware-600/build/sd-usb-candidate/kernel-9288s-tsw600-sd-usb-experimental.bin
python tools/package.py
```

产物在 `firmware-600/build/sd-usb-candidate` 和 `dist`。构建器可传 `--source`、`--donor`、`--toolchain`（此参数指向 bin 目录）；环境变量入口见 `firmware-600/tools/config.py`。全机启动需自行提供 NAND 副本，设置 `BBK9288S_NAND` 后运行 `smoke_sd_boot_qemu.py`，脚本只使用独立副本。本仓库和附件不包含 NAND。

## 截图与验证

![实验内核无卡冷启动，模拟器截图](evidence/sd-usb-boot.png)

上图来自发布内核的真实 QEMU 无卡冷启动和三点校准后界面；原版对照图在 `evidence/stock-boot-no-card.png`。两者该流程均 `A_ready=0`，因此不据此认定 A 盘文件读写已验收。

已完成：11 项静态/单元测试、49 项文件系统组件操作、108 项 USB 组件操作、23 项背光指令/MMIO 测试。SD 初始化/CSD/扇区、NAND 扇区、信号量及 USB setup/payload 使用测试夹具；组件测试不包含物理 SD 总线、USB 枚举、端点 DMA 或主机驱动。**尚未进行听说王 600 真机 SD/USB/背光验收。** `evidence/` 保存先前相同内核哈希的验证材料；CI 会重新执行组件测试并将当次报告放入 Release 包。

发布内核 SHA-256：
`078c62b8e1cef83e6582ad726d8c7133b36c5c59c2106853cc1e1acd5f445dc1`

## 依赖

- 9288S 输入 SHA-256：`767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b`。
- 600 输入 SHA-256：`0f0764b48d1d0302562b1f4e291825787d746e0d9bddd164f1dcbb8d553292dc`。
- 原生 ABI LLVM：`autch/llvm-s1c33@f6e7f2d31f56b80e74f116f96f6fac5ffb126cf7` 加 `toolchain/9288-gnu33-abi.patch`，R6–R9 参数、R4 返回，R15 保留。
- 原始固件输入、固定工具链与支持 F46/F47 寄存器窗口的 QEMU 仅置于**本仓库私有** `build-deps-20261130` Release，`dependencies.lock.json` 锁定 ZIP 哈希。`bootstrap.py` 支持 `--from-dir` 离线读取同名资产并校验。
- 关联应用 SDK：[BBK9288S-sdk](https://github.com/HelloClyde/BBK9288S-sdk)。本工程是二进制补丁构建，不是完整原厂内核源码，不需要把应用 SDK 作为构建子模块。两仓库各用自身私有附件，无跨仓库 PAT 或 CI 密钥。

技术证据及历史分阶段研究见 `firmware-600/`；其中早期报告不是新发布版的独立功能承诺。以本 README、当次构建和 Release 校验清单为准。

## 感谢与权利

感谢用户提供 9288S/听说王 600 固件与问题反馈，BBK、EPSON 原版系统作者，autch 的 LLVM S1C33 后端、QEMU 与 HelloClyde 的模拟器及 ABI 研究。自有补丁源码使用 Apache-2.0；原厂固件、移植二进制片段、商标及外部工具链不因此获得同一许可，见 [NOTICE.md](NOTICE.md)。

## CI 发布方式

main/PR 运行只读构建与组件验证；版本标签在同一 runner 中构建、测试、打包并直接上传本次 Release。账号 Actions 临时产物存储已满，因此不使用 upload-artifact，也不删除其他项目的产物。Release 发布权限仅授予标签任务，普通构建保持只读。
