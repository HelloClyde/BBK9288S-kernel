/* SPDX-License-Identifier: Apache-2.0 */
#include "native_runtime_console.h"
#include "runtime_format_abi.h"

FORMAT_FN(native_runtime_printf)
int native_runtime_printf(const char *format,...)
{
    va_list arguments;
    va_start(arguments,format);
    int count=native_format_core('S',native_console_stdout,format,
                               (const unsigned *)arguments);
    va_end(arguments);
    return count;
}

FORMAT_FN(native_runtime_fprintf)
int native_runtime_fprintf(struct native_console_stream *stream,
                           const char *format,...)
{
    if(stream!=native_console_stdout && stream!=native_console_stderr)return -1;
    va_list arguments;
    va_start(arguments,format);
    int count=native_format_core('S',stream,format,(const unsigned *)arguments);
    va_end(arguments);
    return count;
}
