/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_SPRINTF_H
#define NATIVE_SPRINTF_H
/* C33 varargs begin after two fixed arguments. The word adapter transports
 * legacy addresses in 32-bit registers, with a distinct C function type. */
int native_runtime_sprintf(char *destination,const char *format,...);
int native_format_sprintf_words(unsigned destination,unsigned format,...);
#endif
