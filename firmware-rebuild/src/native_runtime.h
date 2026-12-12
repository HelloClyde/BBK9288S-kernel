/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_RUNTIME_H
#define NATIVE_RUNTIME_H
#include "native_subsystems.h"
void native_runtime_initialize_data(void);
typedef struct {native_addr32 data;unsigned size_flags;} native_heap_record;
_Static_assert(sizeof(native_heap_record)==8,"heap metadata stride");
native_addr32 native_runtime_malloc(unsigned);
native_addr32 native_runtime_calloc(unsigned,unsigned);
native_addr32 native_runtime_realloc(native_addr32,unsigned);
void native_runtime_free(native_addr32);
int native_heap_init(native_addr32,native_addr32);
native_addr32 native_heap_allocate(unsigned);
void native_heap_release(native_addr32);
unsigned native_heap_block_size(native_addr32);
unsigned native_heap_shift_lower(native_addr32,unsigned);
unsigned native_heap_shift_higher(native_addr32,unsigned);
unsigned native_runtime_zero_bytes(native_addr32,unsigned);
unsigned native_runtime_strlen(native_addr32);
native_addr32 native_runtime_strcpy(native_addr32,native_addr32);
native_addr32 native_runtime_memcpy(native_addr32,native_addr32,unsigned);
native_addr32 native_runtime_strcat(native_addr32,native_addr32);
native_addr32 native_runtime_strchr(native_addr32,unsigned);
native_addr32 native_runtime_strrchr(native_addr32,unsigned);
int native_runtime_strcmp(native_addr32,native_addr32);
int native_runtime_strncmp(native_addr32,native_addr32,unsigned);
native_addr32 native_runtime_strncpy(native_addr32,native_addr32,unsigned);
native_addr32 native_runtime_strstr(native_addr32,native_addr32);
native_addr32 native_runtime_memmove(native_addr32,native_addr32,unsigned);
#endif
