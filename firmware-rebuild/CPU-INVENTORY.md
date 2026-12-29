# C33 入口与汇编用量

在 firmware-rebuild 下完成双布局构建和 audit_c_stack.py 后运行以下命令。需要 Python 和 pyelftools。输出文件必须是新路径。

```
python tools/cpu_inventory.py --also build/system-moved/system-C.elf --out build/cpu-inventory.json
```

可以继续追加 --also 指定其他布局的 ELF。主布局使用 build/system-linked。使用 --build 指定外部构建目录时，另传的 ELF 路径仍以当前目录为准。

- rows 按入口名记录源文件、CPU 约定、独立 C 函数体与汇编字节数。入口可能使用和其他入口相同的 C 函数体。
- without_separate_body 中的电源与唤醒入口含有实际 C 语句。定时延迟、累加器和 CPU 控制操作需要另行核对硬件时序。
- supplemental_helpers 单独列出中断返回和词典语音辅助函数。这些函数计入字节，不重复计入原厂入口。
- by_category 和 by_kind 来自主布局栈审计的汇编统计。某些入口符号只覆盖序言，工具会按所在输出段核对大小，并分别检查对应 C 函数体的可执行地址。不能用入口符号大小估计手写指令数。
- layouts 记录实际链接后的符号、地址和段摘要。附加布局按符号和段核对，地址允许移动。此检查不证明所有手写指令都无法由编译器生成，也不证明整机时序或中断嵌套安全。
- external_entries 在编译统计外。仍需单独提供外部模块。镜像、栈报告及 ELF 的完整性应结合对应批次的构建清单核对。
