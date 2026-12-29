/* C33 block dispatch and USB sector adapter contracts. */
#ifndef NATIVE_FS_BLOCK_DISPATCH_H
#define NATIVE_FS_BLOCK_DISPATCH_H
#include "native_fs_physical_io.h"
#include "fs_traversal_abi.h"
#include "native_ros_sync.h"
#define BLOCK_FN(n) __attribute__((used,noinline,section(".c_" #n)))
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_fs_block_read),int(*)(unsigned,unsigned,unsigned,ft_u32)),"existing block reader caller ABI");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_fs_block_write),int(*)(unsigned,unsigned,unsigned,ft_u32)),"existing block writer caller ABI");
#endif
