ENTRY(app_entry)
SECTIONS { . = 0x2700000; .app_entry : { *(.app_entry) } .text : { *(.text*) *(.rodata*) } .other : { *(.data*) *(.bss*) } ASSERT(SIZEOF(.other)==0,"no state") /DISCARD/ : { *(.comment*) *(.note*) *(.llvm_addrsig) } }
