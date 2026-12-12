/* SPDX-License-Identifier: Apache-2.0 */
#include "native_runtime.h"
#include "native_runtime_console.h"
#define FN(n) __attribute__((section(".c_" #n)))
/* Private compiler console records; not the SDK's filesystem u_FAT_FILE. */
struct native_console_record {
    unsigned short flags;
    unsigned char reserved;
    unsigned char padding;
    unsigned descriptor;
};
_Static_assert(sizeof(struct native_console_record)==8,"console record stride");
_Static_assert(__builtin_offsetof(struct native_console_record,descriptor)==4,"console descriptor offset");
extern volatile struct native_console_record native_console_records[3];
extern struct native_console_stream *volatile native_console_stdin;
extern volatile unsigned native_runtime_errno;
extern volatile unsigned native_runtime_initialized;
extern volatile int native_runtime_console_state;

FN(native_runtime_initialize)
int native_runtime_initialize(void)
{
    native_runtime_errno=0;
    for(unsigned i=0;i<3;++i){
        native_console_records[i].flags=69;
        native_console_records[i].reserved=0;
        native_console_records[i].descriptor=i;
    }
    native_console_stdin=(struct native_console_stream*)&native_console_records[0];
    native_console_stdout=(struct native_console_stream*)&native_console_records[1];
    native_console_stderr=(struct native_console_stream*)&native_console_records[2];
    /* Preserve the original unaligned endpoints: heap_init aligns both. */
    (void)native_heap_init(0x023fffff,0x026fffff);
    native_runtime_initialized=1;
    native_runtime_console_state=-1;
    return -1;
}
