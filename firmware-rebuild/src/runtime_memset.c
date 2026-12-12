/* SPDX-License-Identifier: Apache-2.0 - exact ordinary byte fill support. */
#include "fs_path_abi.h"
FN(native_runtime_memset)
fs_addr native_runtime_memset(fs_addr output,unsigned value,unsigned count)
{
    fs_addr original=output;
    while(count--){BYTE(output)=(fs_u8)value;++output;}
    return original;
}
