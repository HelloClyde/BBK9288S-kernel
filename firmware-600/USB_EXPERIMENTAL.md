<!-- 历史分阶段记录；当前发布入口见仓库根 README.md。 -->
# 听说王 600：背光、SD B 盘和 USB 实验版

此包新增 USB 导出 B 盘代码，包含此前的背光及 FAT16 B 文件接口适配。
内核为 `kernel-9288s-tsw600-sd-usb-experimental.bin`。
**USB/SD 组件验证通过，尚未完成真实电脑连线、600 真机或真实 SD 卡验收。**

## 使用方式与边界

目标仍为容量不超过 2GB 的普通 SDSC 卡，FAT16，512 字节扇区。SDHC/SDXC、FAT32 不支持。
保留可恢复的原内核和系统备份，使用已有的内核替换方式，将实验内核作为 `kernel.bin` 测试。
本次没有刷写设备、修改原厂 dump、原始 `kernel.bin` 或活动 NAND。

USB 设计上有两个逻辑磁盘：LUN 0 为内置 A 盘，LUN 1 为 SD B 盘。
电脑分配的盘符由操作系统决定，不一定是 A/B。
LUN 1 导出整张 SD 卡，包含原 MBR/分区；容量取自 600 CSD 解码函数。
无卡或不兼容格式时，第二 LUN 返回未就绪。

使用前关闭机内正在使用 B 盘的程序或文件选择器。存在未关闭的文件/查找句柄时，USB B 会返回未就绪。
USB 获得 B 盘后，机内 B 文件访问暂停；文件对话框回退到 A。
正常弹出或断开后刷新 B 缓存，机内可重新打开电脑修改/新增的文件。
本版每条 READ/WRITE(10) 限制为 128 扇区（64 KiB），更大的请求返回错误，以保护原 USB 缓冲区；
真实 Windows/Linux/macOS 对此限制的兼容性仍需验证。

电脑修改了分区布局或 BPB、或设备检测到拔卡时，B 盘会停用到下次开机。
涉及格式化/重新分区的测试应在重启后重新验收文件系统，不能直接沿用已缓存的卷信息。
普通拷贝与弹出后的缓存恢复已有组件验证；文件拷贝中途拔线、掉电及音频并发尚未硬件验收。

## 参考方式

原厂 600 的此段 BOT 代码也只接受 LUN 0，不能直接换一个函数就导出 B。
本版沿用 9288S 的 USB 传输层，新增第二 LUN 分派，连接已移植的 600 SD 驱动；
加入容量、读写、可移除设备标识、写保护、错误 sense/CSW、弹出和缓存占用处理。
具体原地址及差异见 [research/COMPATIBILITY.md](research/COMPATIBILITY.md)，实现见
[src/usb_bridge.inc](src/usb_bridge.inc)。

## 验证

| 项目 | 结果 |
| --- | --- |
| 单元/静态检查 | 11 项通过，含 KNL 校验、导出表、重定位、USB 挂钩和端点 DMA 原字节检查 |
| SD 文件接口 | 49 条组件执行记录通过 |
| USB | 108 条组件执行记录通过 |
| 背光 | 23 项指令/MMIO 回归通过 |
| 无卡启动 | 经三点校准进入主菜单，与原版对照一致；实际 A 盘应用文件 I/O 未验收 |
| 真机/真实电脑 USB | 待验证 |

USB 测试执行真实 C33 类请求分派、CBW 解码、SCSI 命令表与部分数据阶段状态、原写入完成回调和 CSW 生成。
覆盖容量、MBR/VBR 读取、跨扇区读写、64 KiB 边界、写保护、无卡/拔卡、错误 LUN/CDB、sense 隔离、
弹出/禁止弹出、缓存占用、主机新增跨簇文件后的机内读取，以及 BPB 改变后的锁定。
请求寄存器和 Bulk 缓冲由 GDB 注入；SD 初始化/CSD、合成扇区和 RTOS 信号量是测试替身。
因此这些记录不能证明 USB 线上的枚举、端点 DMA、PC 驱动兼容性或 SD 电气时序已通过。

重建和基础测试步骤见 [SD_EXPERIMENTAL.md](SD_EXPERIMENTAL.md)。额外运行：

```powershell
python firmware-600\tools\test_usb_candidate_qemu.py
python firmware-600\tools\smoke_sd_boot_qemu.py
python firmware-600\tools\package_sd_candidate.py
```

当前构建目录为 `firmware-600/build/sd-usb-candidate`。
实验包包含源码、构建/测试工具、哈希和报告，不含原厂输入、NAND、QEMU 或编译器。
此前的 `9288s-tsw600-sd-experimental.zip` 与背光单项包仍保留。
