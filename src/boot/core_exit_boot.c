/* Complete originals209716E,2008754 and20051AE. No physical power operation. */
#include "native_boot_io.h"
#include "native_system_core_backends.h"
#define CORE_FN(n) __attribute__((used,noinline,section(".c_" #n)))

CORE_FN(native_runtime_StopForever) __attribute__((noreturn))
void native_runtime_StopForever(void)
{
    for(;;){}
}

CORE_FN(native_runtime_ExitProcess) __attribute__((noreturn))
void native_runtime_ExitProcess(int status)
{
    (void)status;
    native_runtime_StopForever();
}

CORE_FN(native_boot_GetWarningFlag)
unsigned native_boot_GetWarningFlag(void)
{
    return *(const volatile unsigned char *)BBK_IO_BOARD_RESET_SEEN;
}
