/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_ENCODED_IMAGE_H
#define NATIVE_GUI_ENCODED_IMAGE_H
#include <stddef.h>
/* Encoded 9288S graphics header from guiExt.h, not a Windows DIB or the
 * expanded T_GUI_Bitmap. The spelling of stuctsize follows the SDK. */
#if !defined(_GUI_EXT_H) && !defined(__RT_GUI_H__)
typedef struct native_image_header {
    unsigned short stuctsize,dataoffset;
    unsigned char type,bitcount,compress,attr;
    unsigned short width,height;
    unsigned long datasize;
} BMP_HEADER;
#endif
#define GUI_BMP_OFFSET(field) offsetof(BMP_HEADER,field)
_Static_assert(sizeof(BMP_HEADER)==16 &&
               GUI_BMP_OFFSET(stuctsize)==0 && GUI_BMP_OFFSET(dataoffset)==2 &&
               GUI_BMP_OFFSET(type)==4 && GUI_BMP_OFFSET(bitcount)==5 &&
               GUI_BMP_OFFSET(compress)==6 && GUI_BMP_OFFSET(attr)==7 &&
               GUI_BMP_OFFSET(width)==8 && GUI_BMP_OFFSET(height)==10 &&
               GUI_BMP_OFFSET(datasize)==12,"encoded image header");
#endif
