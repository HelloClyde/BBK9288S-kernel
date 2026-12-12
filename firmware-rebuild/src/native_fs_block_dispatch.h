/* Private original block-dispatch contracts. Static draft, not selected. */
#ifndef NATIVE_FS_BLOCK_DISPATCH_DRAFT_H
#define NATIVE_FS_BLOCK_DISPATCH_DRAFT_H
#include "fs_traversal_abi.h"
#include "native_ros_sync.h"
/* These two ordinary NAND translation providers are still unrecovered. */
int native_fs_ReadPhysicalSector(unsigned sector,ft_u32 output);
int native_fs_WritePhysicalRange(unsigned first,unsigned inclusive_last,ft_u32 input);
#define BLOCK_WORD(a) (*(volatile ft_u32*)(ft_u32)(a))
#define BLOCK_BYTE(a) (*(volatile ft_u8*)(ft_u32)(a))
#define BLOCK_FN(n) __attribute__((used,noinline,section(".c_" #n)))
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_fs_block_read),int(*)(unsigned,unsigned,unsigned,ft_u32)),"existing block reader caller ABI");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_fs_block_write),int(*)(unsigned,unsigned,unsigned,ft_u32)),"existing block writer caller ABI");
unsigned native_usb_BlockReadCAdapter(unsigned,unsigned,unsigned,unsigned);
unsigned native_usb_BlockWriteCAdapter(unsigned,unsigned,unsigned,unsigned);
#endif
