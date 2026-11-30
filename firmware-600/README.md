<!-- 历史分阶段记录；当前发布入口见仓库根 README.md。 -->
# 9288S 固件适配听说王 600

新增 **背光 + B 盘 FAT16 + USB 双 LUN 实验版**，参考 600 原厂 SD 驱动及 USB 调用路径，保留 9288S 文件接口和结构体布局。
原生 C33 文件操作及盘符选择接口已通过组件测试；**尚未进行听说王 600 真机验收，不能据此认定真实 SD 读写已可用。**

USB 新版、限制与验证范围见 [USB_EXPERIMENTAL.md](USB_EXPERIMENTAL.md)，SD 文件接口与重建步骤见 [SD_EXPERIMENTAL.md](SD_EXPERIMENTAL.md)。
此前的背光单项测试版仍保留，以下背光部分记录对应该版本。

源固件为工作目录里的 `kernel.bin`，KNL 标识 `0100200608021118`，
SHA256 `767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b`。
对照样本为 `.deps\inputs\600-kernel.bin`，
KNL 标识 `0100200701202201`，
SHA256 `0f0764b48d1d0302562b1f4e291825787d746e0d9bddd164f1dcbb8d553292dc`。

## 文件

- `output/9288s-tsw600-sd-usb-experimental.zip`：当前实验包，含内核、源码、构建工具、测试及报告。
- `output/kernel-9288s-tsw600-sd-usb-experimental.bin`：背光 + B 盘 + USB 实验内核。
- `output/9288s-tsw600-sd-experimental.zip`：此前只有 SD 文件接口的实验包，保留供回退。
- `output/kernel-9288s-tsw600-backlight-test.bin`：背光测试固件，长度和原版一致。
- 同名 `.json`：源/输出哈希、每处补丁地址和原始/新字节。
- 同名 `.qemu-validation.json`：原生指令执行验证及 QEMU 身份。
- `tools/patch_firmware.py`：独立补丁生成器，仅依赖 Python 标准库。
- `research/COMPATIBILITY.md`：背光、SD 驱动及文件系统差异的地址依据与待办。

原始 `kernel.bin`、NAND 和原厂 600 dump 均未改写，也未操作物理设备。

## 背光行为

600 原厂会额外配置 `0x00300f47.4`、`0x00300021.5`、`0x00300049[3:2]`。
普通开/关使用 `0x00300f46.4`（低电平开），P2.3 保持高电平。
补丁保留 9288S 的布尔接口：0 关、非 0 开；状态查询改为读取实际控制位。
原来的初始化/开关/查询总共 72 字节，重排后仍然只占这 72 字节。
三处直接调用和 GUI 导出表均已同步修改。

KNL 校验为有符号 16 位半字平方的 64 位总和，存储在文件 `0x18..0x1f`。
算法已同时核对两份原厂 KNL；输出重新计算校验，不修改原有文件大小、装载地址或内存布局。

## 重建与验证

从 `本仓库根目录` 运行，输出名必须尚不存在：

```powershell
python firmware-600\tools\patch_firmware.py kernel.bin --output firmware-600\output\kernel-new-test.bin
python -m unittest discover -s firmware-600\tests -v
```

补丁器会拒绝错误版本、损坏的校验、重复打补丁和原地覆盖。

执行验证所用本地 QEMU 扩大了板级寄存器窗口；旧 0.3.0 发行版只有 `0x00300000..0x003001ff`，
无法访问 600 所需的 `0x00300f46/47`，会返回 GDB E14，不能用它检验这部分。

```powershell
python firmware-600\tools\verify_backlight_qemu.py `
  --qemu .deps\qemu\qemu-system-s1c33.exe `
  --kernel firmware-600\output\kernel-9288s-tsw600-backlight-test.bin `
  --reference .deps\inputs\600-kernel.bin
```

此前背光单项的结果：5 项自动测试通过；23 项补丁指令/MMIO 测试通过；20 项原厂 600 对照测试通过。
执行验证只运行相关函数，使用空白的易失 NAND，不连接已有模拟器或真机。
它覆盖初始化、反复开关、查询、无关寄存器位保持及三处调用返回，
不代表 600 真机完整启动、自动背光超时、休眠唤醒或 SD 读写已验收。

## 真机试验范围

背光单项文件用于已有固件替换/恢复流程中的背光测试，不是整机刷写包。
替换前保留 600 原始内核和系统备份，按原有方式将测试文件命名为 `kernel.bin`。
需要记录启动、任务栏背光反复开/关、超时熄灯/重新点亮，以及休眠/唤醒表现。
背光单项测试版没有 B 盘支持；新增实验版的试验范围以 SD 说明为准。
