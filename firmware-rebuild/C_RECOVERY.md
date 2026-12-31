# 原生函数的 C 恢复实验

在六模块汇编基线之上，先把四个已完整追踪的叶函数改写为 C，再直接链接到它们的原厂入口。没有入口跳板、Hook 或扩展保留区，函数之外的原厂机体字节保持一致；KNL 校验重新计算。这是局部 C 恢复实验，不是此前新增功能的升级固件。

| 原生函数 | 原入口 | 原地址区间大小 | C 源码 |
| --- | --- | --- | --- |
| 背光写入 `native_backlight_set` | `02008428` | 34 字节 | `src/drivers/display/backlight.c` |
| 背光读取 `native_backlight_get` | `0200844a` | 16 字节 | `src/drivers/display/backlight.c` |
| USB 报文解码 `native_usb_decode_cbw` | `020857ec` | 228 字节 | `src/drivers/usb/usb_protocol.c` |
| USB 磁盘数量查询 `native_usb_get_max_lun` | `02086c20` | 172 字节 | `src/drivers/usb/usb_protocol.c` |

这四个函数的代码／全局状态通过 ELF 符号连接。源文件不写硬编码寄存器地址；具体 9288S 地址放在 `profiles/c-recovery-9288s.json`，由链接器绑定。函数本体用 C33 编译器 `-Oz` 编译，链接器检查入口和容量，短于原区间的尾部留空。若超过容量、覆盖另一个入口或存在来自外部的已识别内部跳转，构建会拒绝。本阶段不移动其余原生代码。

## 保留的原厂语义

背光函数只控制原厂端口位，写入参数先截取低 8 位。读取与写入都保留原厂 R4 结果；不能利用 C 的窄参数假定调用者已截断。它仍是原厂 9288S 两级逻辑，听说王 V600 三级逻辑尚未迁入。

GET_MAX_LUN 保留原厂对方向／接收者、配置状态、接口、wValue、wIndex、wLength 的检查和原厂 LUN0 回复。它没有新增 B 盘，也没有放宽参数检查。

CBW 解码保留四字节签名检查、传输长度、方向标记、LUN 校验、错误端点状态及 CDB 复制。原厂按原始长度字节复制 CDB，包括大于 16 的情况；此次先保留这种行为做对照，不在恢复步骤中混入协议加固。即便原驱动不使用返回值，也保留原厂 R4：失败为 3，长度为 0 时为 0，其余为最后一个输出字节的地址。

## 对照验证

`tools/test_c_recovery.py` 启动三台隔离、暂停的 QEMU：原厂镜像、原位 C 实验镜像，以及加载异址 C 代码的原厂镜像。没有连接电脑 USB 主机、打开 NAND 或操作真机。使用同样的输入状态，执行实际 C33 指令后比较原生状态区／寄存器映射字节、返回值、R0–R3、R15 和 SP。

| 函数 | 输入组数 | 范围 |
| --- | --- | --- |
| 背光读取 | 256 | 所有端口值 |
| 背光写入 | 2,048 | 所有端口值，含高位非零的参数与低字节截断 |
| GET_MAX_LUN | 824 | 所有请求类型、配置／接口值，以及各 Setup 字节边界 |
| CBW 解码 | 905 | 所有长度、方向字节、LUN，以及签名、传输长度和固定随机组合 |

共 **4,033 组**通过，包含原位 C 和异址 C 两套对照。异址代码仅在测试中由调试器放到 `02700000`，不写入固件，也不成为系统运行的扩展分区。这个结果证明这四个函数可以重新链接到别处，不能据此宣称整个六模块系统已能搬移。

另对 C 实验固件运行原生 USB 类请求／SCSI 测试，及隔离 NAND 启动、时间设置、资源管理、系统设置、控件查询和 ROS 调度检查。USB 电气、DMA、PC 枚举、反复插拔及真机行为仍未验收。27 项单元检查还约束 C 编译来源、原入口、容量、允许改动区间、原 API／程序记录和默认等价构建。

## 构建

私有输入、工具链、QEMU 的环境变量同主说明。

```powershell
# 默认六模块原厂等价构建
python firmware-rebuild/tools/rebuild_native.py
python firmware-rebuild/tools/rebuild_subsystems.py

# 独立的 C 实验输出，禁止覆盖默认基线目录
python firmware-rebuild/tools/rebuild_subsystems.py --c-profile firmware-rebuild/profiles/c-recovery-9288s.json --out firmware-rebuild/build/c-recovery
python firmware-rebuild/tools/test_c_recovery.py
python -m unittest discover -s firmware-rebuild/tests -v
python firmware-rebuild/tools/test_native_usb.py --kernel firmware-rebuild/build/c-recovery/kernel-9288s-subsystems-rebuilt.bin --out firmware-rebuild/build/c-usb-runtime
```

对照报告在 `build/c-differential/C-differential-validation.json`，逐组摘要在 `cases.json.gz`。异址 ELF、链接脚本和地址在该目录的 `relocated/`。C 实验镜像、ELF/map、C 源码哈希及允许修改范围在 `build/c-recovery/`。有类型的 C 实现位于 `src/`；生成的原生汇编仍由上一阶段生成器维护。

`tools/package_stage3.py` 打包本地源码和实验产物，再从源码 ZIP 解压到无 Git 的全新目录，重建等价基线与 C 镜像、重跑三方对照和单元检查。这个包是开发恢复包，不用于直接替换当前真机固件。

后续继续按窗口、资源管理、设置、ROS 逐段恢复 C，将代码／数据引用交给统一链接后，再迁入现有新增功能。仍存在未解析的动态回调、固定地址原生实现和未分类区域。
