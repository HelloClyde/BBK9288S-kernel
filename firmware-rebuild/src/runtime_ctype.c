/* SPDX-License-Identifier: Apache-2.0
 * Native classification narrows to signed byte and returns the character. */
__attribute__((section(".c_native_runtime_isalpha")))
unsigned native_runtime_isalpha(unsigned value)
{
    int c=(signed char)value;
    if((unsigned)(c-'A')<=25 || (unsigned)(c-'a')<=25)return (unsigned)c;
    return 0;
}
