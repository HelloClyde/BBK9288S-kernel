<!-- 历史分阶段记录；当前发布入口见仓库根 README.md。 -->
# 听说王 600：背光 + B 盘实验版

本版根据原厂 600 的 SD 初始化、卡检测、单扇区读写、CSD 容量和板级配置代码生成。
已完成 B 卷文件接口和原生文件选择器入口接入；尚未在听说王 600 真机验收。
固件是实验内核，不是已验证的整机刷写包。

## 使用范围

- 包含此前的背光适配。
- 目标卡：普通 SDSC 卡，容量不超过 2GB，FAT16，512 字节扇区。
  可解析 MBR 中第一个 FAT16 主分区（类型 04/06/0E），也可解析直接位于 LBA 0 的 FAT16 卷。
- 通过原生 FileDialog 打开文件时，已挂载 B 盘会先出现 A/B 选择菜单。
  文件 API 接受 `B:\` 路径；应用自己写死 A 盘的界面需要另行处理。
- FAT32、SDHC/SDXC 未适配，不能把大卡仅格式化成 FAT16 就视为受支持。
- 当前新增 USB 导出 B 盘实验支持，使用范围见 [USB_EXPERIMENTAL.md](USB_EXPERIMENTAL.md)。
- 检测到拔卡后，B 盘会停用到重新开机；本版不支持直接换卡继续使用。
- SD 格式化接口未接入；原格式化仍针对内置 A 盘。

沿用已有且能够恢复的内核替换方式测试，保留原 600 内核和系统备份。
将实验内核作为 `kernel.bin` 使用前核对随附 SHA256。建议使用已备份、可用于读写试验的小容量卡，关机插卡后再开机。
未操作物理设备，未覆盖工作目录的原始内核、原厂 600 dump 或活动 NAND。

## 验证结论

| 验证 | 结果及边界 |
| --- | --- |
| KNL 头、校验、重定位、文件表和保留区 | 11 项单元/静态检查通过（含原背光补丁测试） |
| B 盘组件 | 49 条执行验证记录通过；真实 C33 FAT 代码，合成 A/B 扇区镜像 |
| 背光回归 | 实验内核上 23 项 C33 指令/MMIO 检查通过 |
| USB 组件 | 108 条执行验证记录；通过 GDB 注入请求/数据，无真实 USB 主机 |
| 无卡启动对照 | 原版及实验版均经校准进入相同主菜单；该流程下 A_ready 为 0，未验收实际 A 盘文件 I/O |
| 听说王 600 真机 | 待验证 |

组件测试包含文件读取、枚举、写入/删除、目录创建、重命名、相对路径、跨扇区读写和 seek，
清空 B 卷状态后重新挂载读取、A/B 数据及卷状态隔离、无卡/拔卡处理和无效分区拒绝。
盘符菜单测试检查原生菜单/对话框调用的参数、选择分派和输出回传，没有渲染真实 GUI。

SD 测试将原厂初始化和 CSD 容量查询替换为测试数据，在重定位后的 SD 扇区入口用合成镜像模拟 I/O。
A 卷组件也使用合成扇区；RTOS 信号量为桩函数。供体的真实无卡返回分支单独执行过。
这些测试不能替代真实卡命令、总线时序、系统完整启动、音频并发或断电后数据一致性的硬件验收。
测试报告显式列出了模拟边界。

## 实现

代码见 [src/sd_bridge.c](src/sd_bridge.c)，移植地址和证据见 [research/COMPATIBILITY.md](research/COMPATIBILITY.md)。

直接移入 600 的整套文件系统会改变 FS_FILE 等结构，原应用不能直接使用。
本版为 B 盘复制一份 9288S 原 FAT16 引擎，保存原文件 ABI，底层连接 600 SD 驱动。
移植覆盖 30 个文件 API 导出、13 个 USB 入口挂钩，以及 882 处原生 API 调用（含文件对话框和 USB）。
SD 的固定 IRAM DMA helper 替换为轮询收发，板级配置、初始化和扇区传输经过原系统总线信号量。
音频同时运行的效果仍需真机确认。

内存保留区为 `0x02400000..0x0241ffff`，128 KiB；原堆下界相应上移，堆上界和下载应用区保持原地址。
KNL 增长 131,106 字节。启动入口复制扩展后恢复原复位地址，并清零尾部装载暂用的原 BSS。

## 重建

在项目根目录运行，需要两份原厂内核及兼容原机 R6–R9 参数/R4 返回 ABI 的 C33 LLVM 工具链：

```powershell
python firmware-600\tools\build_sd_candidate.py `
  --source kernel.bin `
  --donor .deps\inputs\600-kernel.bin `
  --toolchain .deps\toolchain\bin
python -m unittest discover -s firmware-600\tests -v
python firmware-600\tools\test_sd_candidate_qemu.py
python firmware-600\tools\test_usb_candidate_qemu.py
python firmware-600\tools\verify_backlight_qemu.py `
  --qemu .deps\qemu\qemu-system-s1c33.exe `
  --kernel firmware-600\build\sd-usb-candidate\kernel-9288s-tsw600-sd-usb-experimental.bin
```

构建器核对两份固件的固定 SHA256 和 KNL 校验，拒绝将输出覆盖任一输入。
允许重复重建 `build/sd-usb-candidate` 中的派生文件。普通 C33 ABI 工具链不可直接替用。
测试依赖本地 QEMU 的扩大寄存器窗口；旧 0.3.0 版不映射 600 所用的 F46/F47。
单独的无卡冷启动脚本 `tools/smoke_sd_boot_qemu.py` 只使用 NAND 的隔离副本，并将卡检测强制为无卡，
其输出需要另外检查，不属于真实 SD 验证。运行参数关闭模拟器的 `exit-on-halt`，以允许系统正常空闲等待中断。

输出目录包含实验内核及 JSON 地址/哈希清单、组件报告和背光报告。
压缩包不含两份原厂输入、NAND、C33 工具链、QEMU 或大尺寸合成卡镜像。
