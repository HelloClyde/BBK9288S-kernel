#include "native_runtime_console.h"
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_runtime_printf),int(*)(const char*,...)),"one fixed printf parameter");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_runtime_fprintf),int(*)(struct native_console_stream*,const char*,...)),"two fixed fprintf parameters");
int console_probe_printf(void)
{
    return native_runtime_printf("probe %d %u %.2f %s!\n",-7,42u,3.5,"BBK");
}
int console_probe_fprintf(struct native_console_stream *stream)
{
    return native_runtime_fprintf(stream,"%#x:%c %s\n",0x3au,'A',"V600");
}
