/* SPDX-License-Identifier: Apache-2.0
 * These four original public functions each contain exactly one C33 RET.
 * They do not write the destination or provide a conversion in this ROM.
 */
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))

FN(native_gui_Big2Gb)
void native_gui_Big2Gb(unsigned char *dest,const unsigned char *source)
{
    (void)dest;(void)source;
}
FN(native_gui_Unic2Gb)
void native_gui_Unic2Gb(unsigned char *dest,const unsigned char *source,unsigned length)
{
    (void)dest;(void)source;(void)length;
}
FN(native_gui_Gb2Unic)
void native_gui_Gb2Unic(unsigned char *dest,const unsigned char *source)
{
    (void)dest;(void)source;
}
FN(native_gui_Big2Unic)
void native_gui_Big2Unic(unsigned char *dest,const unsigned char *source)
{
    (void)dest;(void)source;
}
