/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_LAUNCHER_FONT_FILES_H
#define NATIVE_LAUNCHER_FONT_FILES_H
#include <stddef.h>
/* The file paths include their NUL and one ROM alignment byte.
 * The on-device copy lengths are one byte shorter than the slots. */
struct BbkFontReloadText {
    unsigned char font_path[24],pen_path[20],read_mode[4];
    unsigned char missing_font[36],caption[12],missing_pen[44];
    unsigned char build_format[8],build_date[12],build_time[12];
};
_Static_assert(sizeof(struct BbkFontReloadText)==172 &&
               offsetof(struct BbkFontReloadText,pen_path)==24 &&
               offsetof(struct BbkFontReloadText,read_mode)==44 &&
               offsetof(struct BbkFontReloadText,missing_font)==48 &&
               offsetof(struct BbkFontReloadText,caption)==84 &&
               offsetof(struct BbkFontReloadText,missing_pen)==96 &&
               offsetof(struct BbkFontReloadText,build_format)==140 &&
               offsetof(struct BbkFontReloadText,build_date)==148 &&
               offsetof(struct BbkFontReloadText,build_time)==160,
               "launcher font labels");
#define BBK_FONT_TEXT(member) (0x222f954u+offsetof(struct BbkFontReloadText,member))
#endif
