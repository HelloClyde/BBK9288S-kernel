/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_RUNTIME_FORMAT_ABI_H
#define NATIVE_RUNTIME_FORMAT_ABI_H
#include <stdarg.h>
#include <stddef.h>
#include "native_runtime.h"
#include "native_runtime_soft.h"
#define FORMAT_FN(n) __attribute__((used,noinline,section(".c_" #n)))
/* The native parser/converter record: all counts are signed 32-bit words.
 * The caller owns the separate 28-byte prefix/conversion buffer. */
struct native_format_state {
    const unsigned *arguments;
    int alignment, sign, zero, alternate, length, width, precision;
    char *text;
    int leading_spaces, leading_zeroes, middle_zeroes, trailing_zeroes;
    int trailing_spaces, prefix_size, first_size, second_size;
};
_Static_assert(sizeof(struct native_format_state)==68,"native formatter record");
_Static_assert(offsetof(struct native_format_state,text)==32,"native text slot");
_Static_assert(offsetof(struct native_format_state,prefix_size)==56,"native counts");
static inline void format_copy(void *d,const void *s,unsigned n)
{ native_runtime_memcpy((unsigned)d,(unsigned)s,n); }
static inline unsigned format_length(const char *s)
{ return native_runtime_strlen((unsigned)s); }
int native_format_emit_packet(unsigned,const char *,int);
int native_format_digit_character(unsigned);
int native_runtime_sprintf(char *,const char *,...);
int native_format_sprintf_words(unsigned,unsigned,...);
int native_format_core(unsigned,void *,const char *,const unsigned *);
char *native_format_conversion(struct native_format_state *,char *,char *);
void native_format_integer(struct native_format_state *,unsigned,unsigned,const char *);
void native_format_float(struct native_format_state *,unsigned,unsigned,const char *);
int native_format_decimal(sf_u64,int *,int,char *);
#endif
