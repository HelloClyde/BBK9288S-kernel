# BBK 9288S 原厂固件 C 复原

这个分支保存原厂固件的 C 复原工程，用于继续恢复、审计和统一编译原有系统。当前快照为 **C1571，开发中**。它包含已还原的 ROS 任务核心、GUI／控件、文件系统、绘图、桌面、系统设置、资源管理及 USB 等代码和对应测试。

`original-firmware-c` 专门维护原厂行为复原；现有升级版本留在 `main`。本分支未接入新增 XP 桌面、USB Debug、SD 兼容和扩展设置等升级功能。

**全系统 C 复原尚未完成，也没有将本快照作为真机可刷写版本验收。** 未还原区域由构建器从用户自行提供的固定原厂镜像提取，明确保留为原生代码或数据；不会将这些区域计作已恢复的 C。C1571 是已选入口的数量，不是完成百分比。

## 构建

需要 Python 3.11+、S1C33 native ABI 工具链、固定版本 QEMU，以及自行提供的原厂内核。输入、工具链和模拟器均不随源码提交。依赖哈希见 [dependencies.lock.json](dependencies.lock.json)，步骤见 [构建说明](docs/BUILDING.md)。

```powershell
$env:BBK9288S_SOURCE = 'D:\inputs\9288s-kernel.bin'
$env:BBK9288S_TOOLCHAIN = 'D:\tools\s1c33-native'
$env:BBK9288S_QEMU = 'D:\tools\qemu\qemu-system-s1c33.exe'
python firmware-rebuild/tools/rebuild_native.py
python firmware-rebuild/tools/rebuild_subsystems.py
python firmware-rebuild/tools/build_system_c.py
```

生成物写入 `firmware-rebuild/build/`，不会提交到 Git。第一步验证原厂固定布局重建；第三步把已恢复 C 统一链接，并重新定向已经审计的引用。仍有原厂代码回退及未分类动态引用，不能据此宣称固件已完全由 C 编译产生。

## 当前状态

[验证范围](docs/VALIDATION.md)区分既有源码快照验证、此次发布树验证和待办边界；[状态清单](docs/RECOVERY_STATUS.json)记录输入与产物哈希。源码位于 [firmware-rebuild/src](firmware-rebuild/src)，入口、ABI 和回调清单位于 [profiles](firmware-rebuild/profiles)。各模块的历史恢复说明保留在 `firmware-rebuild/*.md`，其中旧批次结论仅对应当时的快照。

本分支不上传原厂 KNL、NAND、原机应用集合、PEN／字库、工具链或实验运行镜像。来源及逐项许可范围见 [NOTICE.md](NOTICE.md)。
