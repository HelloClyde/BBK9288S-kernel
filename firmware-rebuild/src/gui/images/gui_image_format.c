/* SPDX-License-Identifier: Apache-2.0
 * 020369C4..020369E4: inspect the actual encoded-image header in native
 * depth, height, width order. Caller words are not truncated to field widths.
 */
#include "native_gui_encoded_image.h"
#include "native_gui_image_format.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
FN(native_gui_image_CheckFormat)
unsigned native_gui_image_CheckFormat(unsigned image,int width,int height,unsigned depth)
{
    if(*(const volatile unsigned char *)(image+GUI_BMP_OFFSET(bitcount))!=depth)return 0;
    if(*(const volatile unsigned short *)(image+GUI_BMP_OFFSET(height))!=(unsigned)height)return 0;
    return *(const volatile unsigned short *)(image+GUI_BMP_OFFSET(width))==(unsigned)width;
}
