# ROS 事件标志与邮箱恢复

`src/kernel/ros/ros_flags_mailboxes.c` 恢复了九个原厂入口的 C 策略。固定输入为 `.deps/inputs/9288s-kernel.bin`，SHA-256 为 `767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b`。边界与 EXT 立即数用 `native_flow.Image` 和 `build_system_c.immediate_value` 核对；反汇编记录在 `build/agent-flags/factory-disassembly.txt`。

| 服务 | 起点 | 结束（不含） |
| --- | --- | --- |
| set_flg | 0209252A | 02092600 |
| clr_flg | 02092600 | 02092644 |
| twai_flg | 02092644 | 0209277C |
| ref_flg | 0209277C | 020927DE |
| snd_msg | 02092842 | 02092900 |
| trcv_msg | 02092900 | 020929F0 |
| ref_mbx | 020929F0 | 02092A58 |
| iset_flg | 02094B30 | 02094B38 |
| isnd_msg | 02094B38 | 02094B40 |

原先给定的 twai_flg / trcv_msg 范围各包含一个独立查询服务；本批将这些查询服务一并恢复。

## 对象与行为

事件标志的四个独立 ROM 根指针位于 `022523D8`、`022523DC`、`022523E0`、`022523E4`，值均为 `02319F1C`。对象按 `root + 20*id` 定位，id 为 1–8；偏移 0/4 为等待双链、8 为当前位图、12 为等待位图、16 为八位模式，其余三字节保留。mode bit 1 选择 OR 等待，未置位为 AND；bit 0 在成功时将整个当前位图清零。clr_flg 实际执行 `pattern &= mask`。

twai_flg 先检查 CPU 锁／禁止调度状态，再检查 id、非零位图、mode 0–3 和 timeout >= -1。队列已有等待者时返回 -63，即使当前位图满足新请求也不改写对象和调用者输出。空队列时先保存 mode、等待位图，再向调用者写入当前位图；轮询不满足返回 -85。阻塞使用 TCB+28 保存调用者输出地址，设置 state bit 2 和 wait_flags 0x10，实际调用已有 C 队列／计时器助手；有限等待保留 tick/epoch 回绕顺序。set_flg 满足队首条件后按原顺序写入唤醒结果、输出位图、清零选择、移除超时链和迁移就绪链，随后调度。

邮箱的三个独立 ROM 根指针位于 `022523E8`、`022523EC`、`022523F0`，值均为 `02319E64`。对象按 `root + 12*id` 定位，偏移 0/4 为等待双链，8 为消息链首。消息首字为 next；发送要求 next 为零，否则返回 -33。无等待者时遍历至消息链尾追加，有等待者则直接交付队首。接收从链首取出消息，并保留该消息的 next 字段。阻塞接收使用 TCB+32 保存输出地址，设置 wait_flags 0x40。唤醒不依据额外推测改写其他状态位。

ref_flg/ref_mbx 保留原厂先写等待任务 id、再读写值的顺序。任务 id 使用原厂低 32 位乘积 `delta*0x38e38e39` 后算术右移三位再加一，避免用除法改变非标准 TCB 指针的行为。ref_mbx 的空消息值为 `0xFFFFFFFF`。中断侧两个转发入口使用普通 C 调用相同服务。

## CPU ABI 与栈

六个服务各保留 24 字节的既有 `service_reti` PSR／RETI 边界，twai_flg 使用 32 字节 `service_reti_arg5`；共 **176 字节必要 CPU 汇编**。所有检查、队列决策和对象操作均为 C，无机器码数组或业务汇编。PSR 掩码仍是固定原厂的 IPL 7 操作。

twai_flg 是 SDK 声明的五参数 API。设入口 SP 为 S，则 `[S]` 是调用者 PC，`[S+4]` 是 timeout。先将 PSR 压入 S-4，再将 `[S+4]` 的 timeout 复制到 S-8；CALL 将 C 体的返回 PC 压到 S-12。于是 C 体入口 SP=S-12，普通 C33 第五参数位于 `[SP+4]`，正是 timeout。C 体返回后丢弃该出参槽，RETI 恢复原 PSR 与调用者 PC。

```asm
ld.w %r4, %psr
sub %sp, 1
ld.w [%sp+0], %r4
ext 3
and %r4, -1
ext 28
or %r4, 0
ld.w %psr, %r4
ld.w %r4, [%sp+2]
sub %sp, 1
ld.w [%sp+0], %r4
call native_ros_twai_flg_body
add %sp, 1
reti
```

该 12 条解码指令的精确审计模板为：

```python
[(0xa404,()), (0x8401,()), (0x5c04,()), (0x73f4,(3,)),
 (0x7404,(28,)), (0xa040,()), (0x5024,()), (0x8401,()),
 (0x5c04,()), 'body_call', (0x8001,()), (0x04c0,())]
```

其中 body_call 必须是无 delay slot 的相对 CALL，准确指向声明的 C 体；边界长 32 字节，自身额外栈为 8 字节，另有 CALL PC 4 字节。栈审计为 `build/agent-flags/flags-mailboxes-own-stack-audit.json`；带 `-fstack-usage` 重编译的对象与测试链接对象逐字节一致。set_flg/twai_flg/snd_msg/trcv_msg 的编译后 C 体自身帧各 8 字节，其余 C 体和两个转发入口自身帧为零。这里没有宣称整个调用链、ISR 嵌套或系统最大栈界限。

## 三路对照

`tools/test_ros_flags_mailboxes.py` 提供可并入统一套件的 `exercise`，也提供独立 main。独立验证将当前 C145 加本批 fragment 的 C 模块分别链接到 `02396000` 与 `02700000`，载入两个私有、停机的原厂 QEMU guest；第三个 guest 执行原厂入口。没有改写内核输入、NAND、真机、alpha 包或共享默认 build 目录。

完整对照 **1,171 组**通过：set_flg/iset_flg 各 159，clr_flg 51，twai_flg 405，ref_flg 24，snd_msg/isnd_msg 各 75，trcv_msg 195，ref_mbx 28。包含参数与上下文错误顺序、第五栈参数、所有合法模式、单等待者拒绝、AND/OR 位图、清零、FIFO、多个等待者、定时和非定时唤醒、context_flags、负优先级、tick/epoch 回绕、调度返回传播及非标准查询指针。

所有 arena／全局字节、定义返回值、TCB+68 的完整 PSR 临时槽，以及外层 PSR／callee-save／SP 都精确相等；无条件码或内存屏蔽。队列和超时助手实际执行，只有调度器上下文转移为返回夹具。实际任务挂起／恢复、竞态和物理中断不在本批范围。

复现命令：

```powershell
python firmware-rebuild/tools/test_ros_flags_mailboxes.py `
  --profile firmware-rebuild/build/agent-flags/private-profile.json `
  --out firmware-rebuild/build/agent-flags/full-validation
python firmware-rebuild/build/agent-flags/audit_private.py
```

结果为 `build/agent-flags/full-validation/flags-mailboxes-validation.json`，逐例摘要为同目录 `cases.json.gz`。主流程应将 `build/agent-flags/profile-fragment.json` 的 functions/bindings/imports 合入统一 profile，并在共享 `audit_c_stack.py` 登记上述 `service_reti_arg5` 模板；本批没有直接编辑这些共享文件。
