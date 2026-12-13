# BBK 9288S 原厂固件 C 复原

`original-firmware-c` 保存原厂行为复原源码，当前为 **C1741 开发快照**：1741 个原入口纳入统一构建，358 个 C 对象／布局。入口数量不代表完成率。

原厂保留代码和未闭合动态引用仍存在，完整系统 C 复原与真机可刷写验收尚未完成。现有升级功能留在 `main`；XP 桌面、USB Debug、V600／SD 适配与扩展设置尚未迁入本分支。

## 构建与现状

需要自行提供固定原厂内核、S1C33 native ABI 工具链、QEMU 和 SDK 头文件；身份见 [dependencies.lock.json](dependencies.lock.json)。本分支不分发原厂 KNL／NAND、字库、工具链或生成固件。

```powershell
$env:BBK9288S_SOURCE = 'D:\inputs\9288s-kernel.bin'
$env:BBK9288S_TOOLCHAIN = 'D:\tools\s1c33-native'
$env:BBK9288S_QEMU = 'D:\tools\qemu\qemu-system-s1c33.exe'
python firmware-rebuild/tools/rebuild_native.py
python firmware-rebuild/tools/rebuild_subsystems.py
python firmware-rebuild/tools/build_system_c.py
```

完整步骤见 [构建说明](docs/BUILDING.md)，各模块的源码范围、验证与剩余依赖见 [详细现状](docs/MODULE_STATUS.md)。

独立发布目录的两个布局共 806 个目标产物与冻结 C1741 逐字一致；[验证说明](docs/VALIDATION.md)区分当前快照、发布目录直接验证与历史限定域测试。代码位于 [src](firmware-rebuild/src)，入口与 ABI 合同位于 [profiles](firmware-rebuild/profiles)。来源和许可范围见 [NOTICE.md](NOTICE.md)。
