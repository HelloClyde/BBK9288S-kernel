/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_RUNTIME_BYTES_H
#define NATIVE_RUNTIME_BYTES_H
#include "native_addr32.h"
/* Firmware addresses are C33 words. These functions retain the original
 * byte operations and return values, including non-libc behavior. */
native_addr32 native_runtime_memset(native_addr32,unsigned,unsigned);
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
