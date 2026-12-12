# 剩余 GAL／2bpp 物理传输恢复

本候选以 C1146 源归档 `504b1a9457b9d9e49eb070180534df56c3fb7071f306a59f3a901f65e403633d` 为祖先，另先接入已封存的 UnpackRow 性能实现 `6b6b757f60f628323e2d2de9c366ab5b8eb11cb67ea118a8f08d3baf657f036a`。新增 19 个实际 C 实现、15 个按原厂字段／复制／构造／调用 CFG 证明的 ROM 方法选择，私有 profile 共 1165 项；数量不表示系统恢复百分比。

`gui_fb2_remaining.c` 恢复物理读行、LSB packed bit／row、图像区域、六个物理 GC 传输方法；`gui_gal_transfer.c` 恢复 palette 和七个 GAL 传输接口。PutHLine 的原厂路径确实调用 `02005B4E`／`02005A98`，不能用已有 MSB BlitRow 替代。GAL GetHLine/GetVLine 的原厂短函数最终恒返回 -1；这是保留原厂已存在的状态行为，不是假实现。零宽物理读行会碰到原厂自动数组之前的字节，不作为普通相等输入；普通有效模式为 160×240、2bpp、非空有效行和明确可读的源 padding。

`raster_pixel.h` 的六个方法字段保留 168B 原厂 GC 前缀，使用真实 SDK 的参数和返回类型。SDK 的完整 GC 是 172B，未宣称两个完整记录名义等价。`GUI_GC_USE_SDK_COLOR_TYPES` 与根 GUI58 已有的同名模式一致，默认编译不变。真实 SDK 15 个间接 caller、22 个头文件闭包有固定哈希；两新产品 TU 的 SDK 模式目标文件与普通目标文件相同。真实编译还拒绝错误返回、const、字段偏移及把 168 当作 SDK 完整大小的断言。

保存时已完成 568 条新矩阵和 8208 条既有图形／位图／GC／字体回归，三路均比较原厂、完整 C 候选、独立 VM 异址 C。64B 自动读行缓冲仅在已完成 DMA 且栈帧已退役后归一化指针身份，其余选定像素、GC、输出和 MMIO 均严格比较。初次 GetHLine 返回差异、错误 MSB helper 路径及先前编译失败全部保留在外部证据中。

`test_runtime_gal_remaining.py` 使用独立、测试后销毁的 DMA 客户机，并临时租用精确组件输入元数据。它通过标准 `test_system_c.py --runtime-families-only --only-function native_gui_fb2_GetHLine` 接入 568 条全族测试。源码封存后的全新构建及此入口的实际复跑在独立验收记录中报告，不能用前述矩阵预先宣称成功。

迁入根 C1206 时，仅追加 19 个函数、15 个 ROM selector 和一个 masks binding，保留根现有 GUI58／Frame／Data1／Console／VM 清理。根已具备 fresh-family 输入扩展时，不覆盖 `runtime_family_guest_scope.py`。这个私有基底仍用原厂 `02004772` 生成初始化数据，并为异址实验临时提供精确 ROM 方法输入；根已有 Data1 时应改用其 `run_initialized_data`，去掉此族持久的 moved ROM 回填，并保持原有完整源／RAM 检查。不能覆盖根已经恢复的初始化入口。

未修改 NAND、原厂输入、alpha.28、已接受的 C841 或真机。原厂其他正常执行路径仍存在，任务栈容量和实际硅片行为尚未完整验证；本候选不是全系统 C 完成版。
