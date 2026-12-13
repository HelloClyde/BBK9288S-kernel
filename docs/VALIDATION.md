# C1741 验证范围

这是原厂系统 C 恢复工作稿，尚非全系统 C 固件。555 个产品 C、头文件、必要汇编和 profile 文件与冻结 C1741 逐字相同；发布只调整必要构建导入与相对路径，并保留旧版中性的 KNL／RSP／config 支持。

## 当前快照与发布目录

冻结源码 ZIP 的 1276 个文件在新目录重建；两个布局各 358 个 C 对象、403 个全部目标产物，共 806 个名称／大小／SHA 相同。8 项标准门以及 Status／Codec 真实最终 ELF 归属、重定位和调用目标检查通过。详见 [冻结 fresh 收据](validation/C1741_FROZEN_FRESH.json)。

本次独立发布目录另从无旧对象／opcode 缓存的新目录直接执行重新资格、原厂分区重建、main、typed、own-stack、metadata、ROS、Open、Count、Audio SDK、moved。806 个目标产物与冻结快照全部相同。另产生的两个 `native/opcode-probe.o` 是 65536 种指令编码的诊断对象，已验证其唯一代码区恰为全部半字顺序；它们单独记录，不计为额外固件模块。初次严格产品名单比较因此失败的记录保留，未改变产品源码或覆盖为业务运行通过。见 [发布目录验证](PUBLICATION_VALIDATION.json)。

## 实际运行与历史证据

冻结 C1741 的 Codec R2 在原厂／主 C／移址 C 三种完整镜像各运行 102 组，共 306 组。测试输入是明确拥有的句柄槽及真实堆分配 context；检查所有 16 个错误守卫、8 种 Status 的 64B 拷贝和输入不变，以及 PCM／MIX／MP3 external-source 的真实释放、堆与信号量平衡。调用端是实际编译的 C 函数指针。镜像归属、callee-save/SP、内存恢复、空 IRQ／cwd 和进程回收检查通过。见 [原始 R2 摘要](validation/C1741_CODEC_SCOPED_RUNTIME.json)。

这不证明其它五家成功析构、ADP 文件回写、AudioOpen／音频向量写入者／后台 worker 或硬件 DMA。PCM 64B 调用执行实际 DMA-copy 供应者的小块 CPU 分支。R1 的测试地址下界错误记录保留在 [失败摘要](validation/C1741_CODEC_FAILED_R1.json)，固件源码未因此修改。

C1716 曾通过真实 RAM NAND 格式化、挂载、文件读写／改名／删除与分类器的三镜像对照；它是固定 QEMU 的 RAM 介质，不是实体 NAND、SD 或 USB 验收，也未冒充 C1741 新运行。见 [历史 FS 摘要](validation/C1716_FS_SCOPED_HISTORY.json)。

GUI／ROS／词典等历史限定域结果与仍保留的 UI23 严格地址比较失败、MultiEdit legacy1000 差异、Audio161 超时详见 [模块现状](MODULE_STATUS.md)和历史清单；当前构建通过不将这些边界自动改成已解决。

## 尚未验收

完整 GUI 冷启动与所有后台／内置程序；普通与动态原厂机器码依赖清零；低地址显示、IRAM 关机／唤醒及缺失的目标 RAM200 启动输入；跨调用／递归／任务／IRQ 的总栈与最终内存预算；实体 USB 重连、SD、掉电持久化及 BBK 9288S／BBK V600 真机。

当前 339848B C 模块及已声明 CPU 边界只是可审计布局。构建仍使用外部原厂输入保留未恢复区域，不能把它当作仅由 C 生成的全系统镜像。

本次发布稿还使用可移植驱动实际复跑同样三种完整镜像的306场景，严格行比较和全部清理条件通过。见 [发布稿运行摘要](validation/C1741_PUBLICATION_CODEC_RUNTIME.json)。首次移植保留了旧传输模块导入而在任何guest启动前失败，改用本分支 `rsp_transport.TestRemote` 后通过；产品 C 未修改。
