# ROS 定时器注册、开关与查询恢复

`src/kernel/ros/ros_timer_services.c` 将七个独立入口恢复为 C。注册、注销、开关、截止计算、查询与版本字段均为实际 C 算法；五个服务入口仅复用现有 `service_reti` CPU 边界。队列移除和稳定排序调用已恢复的 C 函数，不包含原厂机器码数组。

| 入口 | 原厂范围（末端不含） | ABI |
| --- | --- | --- |
| def_cyc | `0209355A..02093636` | `int(id, handler, action, SYSTIME*)` |
| act_cyc | `02093636..020936E0` | `int(id, action)` |
| def_alm | `020936E0..020937EE` | `int(id, handler, mode, SYSTIME*)` |
| ref_cyc | `020937EE..0209386C` | `int({SYSTIME left; unsigned enabled;}*, id)` |
| ref_alm | `0209386C..020938E2` | `int(SYSTIME*, id)` |
| vchk_timer | `020931A4..020931BE` | `int(void)` |
| get_ver | `02092BF0..02092C36` | `int(T_VER*)` |

`def_alm` 的真实末端是 `020937EE`；紧随其后的两个查询入口各有完整 PSR 保存、屏蔽与 RETI，不是同一函数的内部块。公开注册／开关、版本和 vchk_timer 声明通过 SDK `RT_table/RT_OS.h` 核对；SYSTIME、T_VER 通过 `ros33/itron.h` 核对。相邻查询入口未见 SDK 表导出，其 ABI 根据原厂参数寄存器、读写宽度与行为对照恢复。SDK 两文件 SHA256 分别为 `a102d7febda91c840a354d5702a379cc1552a39d2e94fadf540ae311d53a737f`、`7cbe59716589726e8b803aa9c230abd22f021672fb54015def43e6956599ad8d`。

原厂输入 SHA256 为 `767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b`。原厂完整指令记录保存在 `build/agent-timers/original-disassembly.txt`，通过 `native_flow.Image` 解码，分支及 EXT 常量通过 `immediate_value` 核对。ROM 中五个根指针地址分别是 `02252414/18/1C/20/24`，内容依次为 `0231A52C/0231A52C/0231A64C/0231A52C/0231A64C`。36 字节 callback 布局沿用 `native_ros_irq.h`；编号为 1..8。

## 保留的原厂行为

- 注册／开关／查询的非法编号统一返回 -33。`time == (SYSTIME*)-1` 表示注销，在 mode/action 校验之前处理，清 flags 并移除链表；handler 不作额外校验。
- def_cyc 拒绝全零周期及大于 1 的 action，但接受 epoch 高位为 1 的非零周期。action=0 的周期也会排入定时队列。act_cyc 只接受 action 0..3，要求 flags **恰好**等于 1；位 1 触发移除、从当前时间重算并重新排序，随后将 enabled 写为 action 去掉位 1。
- act_cyc 无重初始化位时仅改 enabled；不自动移除或重新计算截止。此处保留原厂开关语义，与回调退出路径自身的重排规则分别处理。
- def_alm 的绝对时间按 signed 16-bit epoch 比较，epoch 相等才按 unsigned tick 比较，允许恰好当前时刻。相对时间仅拒绝负 epoch，允许全零延时。flags 必须等于 2 的 alarm 查询独立验证。
- 相对截止使用 16-bit epoch 加法和 32-bit tick 进位；溢出时对 epoch 和加一。队列排序使用既有 signed epoch、unsigned deadline 的稳定 C 插入算法。服务重初始化的进位规则与 `ret_tmr` 中已记录的原厂重排 quirk 不混同。
- 查询先写 tick 差，再写 epoch 差，再根据重新读取的 tick 决定借位；cyclic 最后写 enabled。SYSTIME 偏移 2 的填充不写。输入／输出与 callback、时钟及任务字段重叠时，保留 volatile 读写次序。
- vchk_timer 查询的是任务等待定时链 `02319E10`，返回非空布尔值，不是 callback 队列状态。get_ver 对 NULL 返回 -33，其余依次写 10 个半字：`0, 0091, 5302, 0100, 0, 0, 0, 0, 0, 8000`。

## 独立对照与 CPU 边界检查

复现：

```powershell
python firmware-rebuild/tools/test_ros_timer_services.py
```

工具读取主 profile 的快照，在私有目录添加本组 fragment，调用 `link_c_module.build` 分别链接到 `02396000` 与 `02700000`，加载到两份私有、停机的原厂 QEMU guest；另用未修改原厂 guest 作第三方 oracle。两份 C 模块使用实际 C 队列 helper，没有 timer／queue／调度器陷阱。结果保存在 `build/agent-timers/timer-services-validation.json`，逐用例摘要在 `timer-services-cases.json.gz`。

独立验证结果 **PASS，946 组三路对照**：def_cyc 281、act_cyc 263、def_alm 246、ref_cyc 75、ref_alm 70、vchk_timer 5、get_ver 6。本组 C 源码 SHA256 为 `e94e74a4a9f4620fdd3819ae85bef208bf5270e8b975f8568f1b81af9953cf4c`。

测试包括七个入口的错误次序、注销 sentinel、边界编号、精确 flags、开关／重启、符号 epoch 与 tick 的进位／借位、排序与相等截止、pending 链移除、输入／输出别名及版本字段。完整比较 8KB arena 和 3KB ROS 全局区域，包括 callback 全字段与 TCB 偏移 68。服务入口外层 PSR、C33 保存寄存器及 SP 严格检查；无条件码归一化。普通 get_ver／vchk_timer 的返回与副作用比较，不承诺它们保留条件码。

`timer-services-own-stack-audit.json` 使用现有 `cpu_boundary` 和 `own_frame` 检查链接机器指令。五个 24 字节入口均精确匹配 `service_reti`，共 120 字节 CPU 汇编；算法体全部为 C。def_cyc／act_cyc／def_alm 自身帧分别为 8／8／12 字节，两个查询、版本与 vchk_timer 自身帧为 0。不把裸入口的零编译器局部栈当作算法体预算；此数不包含调用返回 PC、callee 或中断帧，不是整机栈上界。

## 合入接口与限制

`build/agent-timers/profile-fragment.json` 提供 functions、bindings、imports 和 ABI。主 profile 合入前，此批保持独立模块验证；尚未修改统一 profile、公共头或系统总测试。主代理需将 `exercise` 接入 `test_system_c.py` 的 selected 与 full 两条路径，并将 scope/count 写入总收据：

```python
from test_ros_timer_services import exercise as timer_service_cases
timers = timer_service_cases(guests, lookup, out, only=set(a.only_function or []))
partial['per_function'].update(timers['per_function'])
partial['cases'].extend(timers['cases'])
# full path: omit only=..., then counts.update / records.extend
```

本批仅执行固定 QEMU 的独立对照与自身栈审计。没有修改原始 NAND、alpha.28、Git、刷机、GUI 或 USB/SD 状态；不据此声称整机 GUI、USB、SD 或真机回归已完成。统一链接、引用重定位、全量回归、冷启动及源码归档由主代理合入后执行。
