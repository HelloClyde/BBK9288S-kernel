/* SPDX-License-Identifier: Apache-2.0 - original raw-word double absolute. */
#include "native_input_calibration.h"
__attribute__((used,noinline,section(".c_native_runtime_DoubleAbsolute")))
sf_u64 native_runtime_DoubleAbsolute(sf_u64 value)
{
    return value & 0x7fffffffffffffffULL;
}
