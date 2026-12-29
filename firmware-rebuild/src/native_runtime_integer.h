/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_RUNTIME_INTEGER_H
#define NATIVE_RUNTIME_INTEGER_H
/* C33 word ABI: map_divide implements __divsi3 and the historical
 * signed_divide label implements __udivsi3. Preserve the compiler
 * bindings and pass raw words, including for negative numerators. */
unsigned native_runtime_map_divide(unsigned,unsigned);
unsigned native_runtime_signed_divide(unsigned,unsigned);
unsigned native_runtime_signed_remainder(unsigned,unsigned);
unsigned native_runtime_unsigned_remainder(unsigned,unsigned);
#endif
