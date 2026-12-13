/* Standalone original20051AE, extracted unchanged from sealed Core3. */
#include "native_system_core_backends.h"
#define CORE_FN(n) __attribute__((used,noinline,section(".c_" #n)))

CORE_FN(native_boot_GetWarningFlag)
unsigned native_boot_GetWarningFlag(void)
{
    return *(const volatile unsigned char *)0x238000bu;
}
