# BBK9288S / 听说王 600 统一实验内核

**v0.2.0-alpha.5 · 私有开发测试版**。同一个 `kernel-9288s-tsw600-auto-experimental.bin` 在启动时选择硬件路径：匹配已采集的听说王 600 引导器时启用原厂三态背光、SD B 盘及 USB 双 LUN；未匹配则保留 9288S 两态背光、NAND 及单 LUN USB。

系统原有 USB 入口增加“普通磁盘模式 / Debug 调试模式”。Debug 使用后台 CDC 串口，支持截图、GUI 按键、RAM 读取、A 盘文件上传/下载及停止服务；检测到 USB 供电时暂停自动待机/关机和背光超时，拔线后恢复原设置；ZIP 附电脑客户端。切回磁盘模式会先停止调试并恢复原驱动。修复 600 关机后背光残亮：按早期机型识别选择独立的内部 SRAM 关机代码，最后端口复位阶段按 600 原厂写入 `F46=0x10`，9288S 仍用原关机代码。新增掉电校准记录：校准成功后保存原生三点数据到 A 盘双份校验文件，冷启动时恢复；首次使用需要校准一次，手动重校准会更新记录。记录缺失、损坏或 A 盘不可用时保留原校准流程。使用步骤和验证边界见 [USB_DEBUG.md](USB_DEBUG.md)。

识别依据是一个已知引导版本的向量表及固定代码，提前读取并缓存；不是运行时 GPIO 值，也不是统一内核自身的版本字符串。用户两次采集的 16 页摘要一致，v2 同时提供了结构完整且相互重叠一致的代码样本。**尚未证明此指纹是跨全部产品版本唯一的硬件 ID，9288S 真机和其他 600 引导版本仍待验证。** 详细边界见 [MODEL_SELECTION.md](MODEL_SELECTION.md)。

## 快速开始

当前 v0.2.0-alpha.5 源码通过私有仓库的 `main` 分支提供，构建输出在 `dist/v0.2.0-alpha.5/`；本版成品尚未作为 Release 发布，上一版可从本仓库 [Releases](../../releases) 获取。使用本版唯一的 BIN 和 `SHA256SUMS.txt`。核对 SHA-256 后，按现有替换/恢复流程将它命名为 `kernel.bin`。这是 KNL 内核，不是整机刷机包；保留原机内核和已有恢复途径。没有手工选择机型的步骤。

匹配 600 时，实体按键、菜单和状态栏背光入口循环 `0 → 1 → 2 → 0`；模式对应原厂代码中的关闭及两种亮度状态。超时关闭/旧 GUI 布尔开灯请求可恢复最近的非零模式。状态栏仍使用原有开/关图标，没有伪造新的亮度图标。未匹配时这些入口只循环 0/1，且不操作 600 专用背光寄存器。

匹配 600 时，B 盘要求普通 SDSC、512 字节扇区、FAT16、最大 2 GiB；支持第一 FAT16 MBR 分区或 superfloppy，不支持 SDHC/SDXC/FAT32。SD 只在 B 路径、文件选择器或 USB B 请求时挂载，不在 A 盘必经初始化阶段探测。USB 占用时机内 B 文件访问暂停，结束时刷新缓存；拔卡/分区布局变化会停用 B 到重启。单次 USB READ/WRITE(10) 最大 64 KiB。

Windows 构建需要 Python 3.11+、Git、GitHub CLI、MinGW GCC，以及本私有仓库读取权限：

```powershell
git clone https://github.com/HelloClyde/BBK9288S-kernel.git
cd BBK9288S-kernel
python tools/bootstrap.py
python -m pip install -r debugger/requirements-build.txt
python firmware-600/tools/build_sd_candidate.py
python firmware-600/tools/build_sd_candidate.py --target 9288s-reference
python firmware-600/tools/verify_bootstrap_alignment.py
python -m unittest discover -s firmware-600/tests -v
python firmware-600/tools/test_sd_candidate_qemu.py
python firmware-600/tools/test_usb_candidate_qemu.py
python firmware-600/tools/verify_model_backlight_qemu.py
python firmware-600/tools/test_unified_model_qemu.py
python firmware-600/tools/test_debug_candidate_qemu.py
python firmware-600/tools/test_debug_idle_qemu.py
python firmware-600/tools/test_debug_files_qemu.py
python firmware-600/tools/test_shutdown_qemu.py
python firmware-600/tools/test_calibration_qemu.py
python tools/build_debug_client.py
python tools/package.py
python tools/verify_release.py dist/v0.2.0-alpha.5
```

`9288s-reference` 只生成未修改的原厂对照供回归，不是第二份发布固件。发布输出只有一个 BIN；原始固件输入、NAND、工具链不进入源码包。构建器的 source/donor/toolchain 可通过参数或 `firmware-600/tools/config.py` 环境变量配置。

本版修正真机 `bus error / PC=0241F020` 对应的启动入口恢复指令：对仅 2 字节对齐的入口改用 16 位写入；清理加载尾部也按 16 位精确结束。新增独立于 QEMU 的严格对齐检查，可在原 v0.1.0-alpha.3 BIN 上报出与照片一致的地址。v0.1.0-alpha.2 / v0.1.0-alpha.3 的这段启动代码均存在缺陷，不建议继续使用。详见 [启动排查记录](firmware-600/research/BOOT_ALIGNMENT.md)。

保留 v0.1.0-alpha.3 的 USB 会话清理修正与连续三轮重入/读写回归；真机重连效果仍待确认。见 [USB 排查记录](firmware-600/research/USB_RECONNECT.md)。

## 截图与验证

![原生 GUI 中的 USB 模式菜单，QEMU，控制器调用为夹具](evidence/usb-mode-menu.png)

![统一镜像的未识别/原机兼容路径，QEMU](evidence/unified-native-boot.png)
![同一镜像注入已采集引导片段后的 600 路径，QEMU](evidence/unified-600-boot.png)

两个截图来自**同一哈希镜像**和独立 NAND 副本冷启动。600 分支的引导器片段是受控注入夹具，不是完整 600 硬件模拟；两流程 `A_ready=0`，截图不证明 A 盘文件 I/O。原始 NAND 未修改或上传。

已完成：125 项单元/静态、文件事务故障及客户端模型检查、50 条 FAT 文件系统组件操作、176 条 USB 组件操作、100 条分机型背光操作、52 条统一镜像选择/兼容操作。新增 79 条 Debug C33/客户端协议操作，以及真实 GUI/ROS 调度下的三轮后台启动→切回磁盘（USB 控制器及最终磁盘窗口为夹具）；配套 EXE 完成无设备界面启停检查。新增实际 C33 文件协议 → GUI 钩子 → 原生 A FAT 的中文上传/覆盖/下载验证（264 次扇区操作，NAND 扇区/任务调度使用夹具），以及原生 RTC/七处消费入口的 USB 供电空闲抑制和拔线恢复检查。新增 41 个原生 SRAM 关机场景：复现旧 600 代码在最后端口复位时重新开灯，验证不同亮度、USB 有无供电下在 SLP 指令前背光均关闭；使用内部 SRAM 代码执行、GUI 通知夹具，不等于真机断电或完整唤醒验收。新增 22 个校准组件场景：原生 FAT/校准算法、全新 QEMU 进程清空 RAM 后恢复、手动更新、校验/版本/机型/屏幕不匹配回退、原生非法点拒绝和 I/O 失败保护。NAND 扇区及信号量使用夹具。完整 NAND 副本在原厂对照和新版中均 `A_ready=0`，故没有整机 NAND 保存/掉电验收结论。另有 327752 条自定义启动指令的严格对齐执行检查，仅覆盖新增引导片段。新验证覆盖早期识别缓存、向量和每个代码窗口不匹配时拒绝、后期 RAM 变化不改变结果、同一镜像的原厂 9288S GPIO 等价行为、两态界面、A 文件读取成功/B 拒绝、单/双 LUN 分派。SD/NAND 扇区、ROS 信号量和 GUI 通知使用夹具，不能代替物理 SD、USB 枚举/DMA、真实亮度或整机验收。

用户旧实验版在 600 上生成的 v1/v2 探测报告证明普通下载应用运行并写出报告；它们不是新统一镜像的真机验收。首次黑屏原因尚未确定。QEMU system_reset 没有完整经过真实引导链，旧复位观察不算通过；本次也不声称修复了真机首次启动或完整软复位。

## 依赖及来源

- Debug 上游：HelloClyde/BBK9288-debug 固定提交 `d8a1ee4cf8c1dde65b85481bd3deedb22cdb7f78`，GPL-3.0-only。PC 依赖固定为 pyserial 3.5、Pillow 12.3.0、PyInstaller 6.16.0；GCC 仅用于控制器模型，固件仍使用下列 LLVM。

- 原厂 9288S：KNL `0100200608021118`，SHA-256 `767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b`。
- 原厂 600：KNL `0100200701202201`，SHA-256 `0f0764b48d1d0302562b1f4e291825787d746e0d9bddd164f1dcbb8d553292dc`。
- 匹配表：`firmware-600/research/TSW600_LOADER_SIGNATURE.json`，来自用户 v2 真机只读报告，原始报告 SHA-256 保留于文件；不含用户完整 RAM 或 NAND 转储。
- LLVM：`autch/llvm-s1c33@f6e7f2d31f56b80e74f116f96f6fac5ffb126cf7` 加 `toolchain/9288-gnu33-abi.patch`，原生 ABI 为 R6–R9 参数、R4 返回、R15 保留。
- 原始 KNL、工具链及 QEMU 从本仓库私有 `build-deps-20261130` Release 获取，ZIP 哈希在 `dependencies.lock.json`。支持 `bootstrap.py --from-dir` 离线校验。外部工具链源码逐字节可复现性尚未建立。
- 应用 SDK：[BBK9288S-sdk](https://github.com/HelloClyde/BBK9288S-sdk)。本工程为二进制补丁构建，不把应用 SDK 作为内核链接依赖，也不使用跨私有仓库 PAT。

## 感谢与权利

感谢 [BBK9288-debug](https://github.com/HelloClyde/BBK9288-debug) 的 CDC/协议/客户端实现，以及用户提供原厂固件、600 真机探测和启动/背光反馈，BBK/EPSON 系统作者、autch、QEMU 项目及 HelloClyde 的模拟器和原生 ABI 工作。自有补丁源码默认使用 Apache-2.0；9288 Debug 派生代码使用 GPL-3.0-only；原厂固件/引导代码片段和外部工具链保留各自权利，详见 [NOTICE.md](NOTICE.md)。仓库保持私有。

## CI 发布

main/PR 使用只读权限构建并运行组件验证。标签在同一 runner 中构建、校验、打包并上传本次 Release，写权限只授予标签任务。账号 Actions 临时产物存储已满，故不使用 upload-artifact，不删除其他项目产物。历史 `firmware-600/` 分阶段文档和旧 evidence 仅描述对应旧版本。

本次本地 QEMU 冷启动另有一次在原生 SRAM 地址 `00003F38` 因不支持的指令 `00DC` 停止，同一 BIN 重跑到桌面；尚未确定是模拟器还是固件原因。该观察保留在 `evidence/debug-boot-observations.json`，不将成功截图当作启动稳定性验收。
