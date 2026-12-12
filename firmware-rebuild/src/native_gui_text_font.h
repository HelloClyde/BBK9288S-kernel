/* $id:guiGdi.h  V1.0 2001/10/10 */

/******************************************************************************
 *  This source code has been made available to you by SEIKO EPSON  on
 *  AS-IS.Anyone receiving this source is licensed under
 *  SEIKO EPSON copyrights to use it in any way he or she deems fit,including
 *  copying it,modifying it,compiling it,and redistributing it either with
 *  or without modifictions.
 *
 *
 *  Any person who transfers this source code or any derivative work must
 *  include the SEIKO EPSON copyright notice, this paragraph,and the preceding
 *  two paragraphs in the transferred software.
 *
 *
 *       COPYRIGHT SEIKO EPSON CORPORATION 2001
 *     LICENSED MATERIAL - PROGRAM PROPERTY OF EPSON
 *****************************************************************************/

/* Recovery algorithms: SPDX-License-Identifier: Apache-2.0. */
#ifndef NATIVE_GUI_TEXT_FONT_H
#define NATIVE_GUI_TEXT_FONT_H
#include <stddef.h>
#include "dc_abi.h"
#undef FN
#include "raster_pixel.h"
#ifndef GUI_TEXT_USE_SDK_FONT_TYPES
#define LEN_FONT_NAME 15
#define LEN_DEVFONT_NAME 79
struct T_GUI_DevFont;
typedef struct T_GUI_DevFont T_GUI_DevFont;

typedef struct T_GUI_LogFont {
    signed char type [LEN_FONT_NAME + 1];
    signed char family [LEN_FONT_NAME + 1];
    signed char charset [LEN_FONT_NAME + 1];
    unsigned long long style;
    int size;
    int rotation;
    T_GUI_DevFont* sbc_devfont;
    T_GUI_DevFont* mbc_devfont;
} T_GUI_LogFont;
typedef T_GUI_LogFont*   T_GUI_pLogFont;

#define MAX_LEN_MCHAR               4
typedef struct T_GUI_WordInfo
{
    int len;
    unsigned char delimiter;
    int nr_delimiters;
} T_GUI_WordInfo;

typedef struct T_GUI_CharsetOps
{
    int nr_chars;
    int bytes_per_char;
    int bytes_maxlen_char;
    const signed char* name;
    signed char def_char [MAX_LEN_MCHAR];

    int (*len_first_char) (const unsigned char* mstr, int mstrlen);
    int (*char_offset) (const unsigned char* mchar);

    int (*nr_chars_in_str) (const unsigned char* mstr, int mstrlen);

    unsigned (*is_this_charset) (const unsigned char* charset);

    int (*len_first_substr) (const unsigned char* mstr, int mstrlen);
    const unsigned char* (*get_next_word) (const unsigned char* mstr,
                int strlen, T_GUI_WordInfo* word_info);

    int (*pos_first_char) (const unsigned char* mstr, int mstrlen);

} T_GUI_CharsetOps;

typedef struct T_GUI_FontOps
{
    int (*get_char_width) (T_GUI_LogFont* logfont, T_GUI_DevFont* devfont,
            const unsigned char* mchar, int len);
    int (*get_str_width) (T_GUI_LogFont* logfont, T_GUI_DevFont* devfont,
            const unsigned char* mstr, int n, int cExtra);
    int (*get_ave_width) (T_GUI_LogFont* logfont, T_GUI_DevFont* devfont);
    int (*get_max_width) (T_GUI_LogFont* logfont, T_GUI_DevFont* devfont);
    int (*get_font_height) (T_GUI_LogFont* logfont, T_GUI_DevFont* devfont);
    int (*get_font_size) (T_GUI_LogFont* logfont, T_GUI_DevFont* devfont, int expect);
    int (*get_font_ascent) (T_GUI_LogFont* logfont, T_GUI_DevFont* devfont);
    int (*get_font_descent) (T_GUI_LogFont* logfont, T_GUI_DevFont* devfont);

    unsigned (*char_bitmap_size) (T_GUI_LogFont* logfont, T_GUI_DevFont* devfont,
            const unsigned char* mchar, int len);
    unsigned (*max_bitmap_size) (T_GUI_LogFont* logfont, T_GUI_DevFont* devfont);
    const void* (*get_char_bitmap) (T_GUI_LogFont* logfont, T_GUI_DevFont* devfont,
            const unsigned char* mchar, int len);

    const void* (*get_char_pixmap) (T_GUI_LogFont* logfont, T_GUI_DevFont* devfont,
            const unsigned char* mchar, int len, int* pitch);
         /* Can be NULL */

    void (*start_str_output) (T_GUI_LogFont* logfont, T_GUI_DevFont* devfont);
         /* Can be NULL */
    int (*get_char_bbox) (T_GUI_LogFont* logfont, T_GUI_DevFont* devfont,
            const unsigned char* mchar, int len,
            int* px, int* py, int* pwidth, int* pheight);
         /* Can be NULL */
    void (*get_char_advance) (T_GUI_LogFont* logfont, T_GUI_DevFont* devfont,
            int* px, int* py);
         /* Can be NULL */

    T_GUI_DevFont* (*new_instance) (T_GUI_LogFont* logfont, T_GUI_DevFont* devfont,
            unsigned need_sbc_font);
         /* Can be NULL */
    void (*delete_instance) (T_GUI_DevFont* devfont);
         /* Can be NULL */
} T_GUI_FontOps;

struct T_GUI_DevFont
{
    signed char             name [LEN_DEVFONT_NAME + 1];
    unsigned long long            style;
    T_GUI_FontOps*         font_ops;
    T_GUI_CharsetOps*      charset_ops;
    struct T_GUI_DevFont* sbc_next;
    struct T_GUI_DevFont* mbc_next;
    void*            data;
};

#endif
typedef T_GUI_LogFont TextLogFont;
typedef T_GUI_DevFont TextDevFont;
typedef T_GUI_FontOps TextFontOps;
typedef T_GUI_CharsetOps TextCharsetOps;
typedef struct {TextCharsetOps *charset_ops;int nr_chars,width,height;const unsigned char *bitmap;unsigned bitmap_bytes;} TextRawFontInfo;
typedef struct {int width,height;} TextExtent;
_Static_assert(sizeof(TextLogFont)==72 && offsetof(TextLogFont,sbc_devfont)==64 && offsetof(TextLogFont,style)==48,"SDK logfont");
_Static_assert(sizeof(TextDevFont)==108 && offsetof(TextDevFont,font_ops)==88 && offsetof(TextDevFont,data)==104,"SDK devfont");
_Static_assert(sizeof(TextFontOps)==68 && sizeof(TextCharsetOps)==48 && sizeof(TextRawFontInfo)==24,"font operation records");
#define TEXT_FN(n) __attribute__((section(".c_" #n),used,noinline))
extern volatile unsigned char *volatile native_gui_text_front_pixels;
extern volatile unsigned char native_gui_text_glyph_buffer[],native_gui_text_variant_buffer[];
extern struct u_FAT_FILE *volatile native_gui_text_font_file;
extern const volatile unsigned char native_gui_text_ROM12_symbols[],native_gui_text_ROM12_letters[],native_gui_text_ROM16_GBK[];
unsigned native_runtime_strlen(unsigned);
unsigned native_runtime_memcpy(unsigned,unsigned,unsigned);
unsigned native_runtime_memset(unsigned,unsigned,unsigned);
int native_gui_internal_RefreshDCClip(volatile DC*,unsigned);
unsigned native_gui_text_CharacterVariant(const unsigned char*);
int native_gui_text_ISOCharLength(const unsigned char*,int);
int native_gui_text_ISOCharOffset(const unsigned char*);
int native_gui_text_ISOCharCount(const unsigned char*,int);
int native_gui_text_GB2312CharLength(const unsigned char*,int);
int native_gui_text_GB2312CharOffset(const unsigned char*);
int native_gui_text_DBCSCharCount(const unsigned char*,int);
int native_gui_text_GBKCharLength(const unsigned char*,int);
int native_gui_text_GBKCharOffset(const unsigned char*);
int native_gui_text_RawCharWidth(TextLogFont*,TextDevFont*,const unsigned char*,int);
int native_gui_text_RawStringWidth(TextLogFont*,TextDevFont*,const unsigned char*,int,int);
int native_gui_text_RawWidth(TextLogFont*,TextDevFont*);
int native_gui_text_RawHeight(TextLogFont*,TextDevFont*);
int native_gui_text_RawSize(TextLogFont*,TextDevFont*,int);
int native_gui_text_RawDescent(TextLogFont*,TextDevFont*);
unsigned native_gui_text_RawBitmapSize(TextLogFont*,TextDevFont*,const unsigned char*,int);
unsigned native_gui_text_RawMaxBitmapSize(TextLogFont*,TextDevFont*);
const void *native_gui_text_RawBitmap(TextLogFont*,TextDevFont*,const unsigned char*,int);
void native_gui_text_BlitGlyph(volatile GC*,int,int,int,int,unsigned,unsigned,const unsigned char*);
void native_gui_text_DrawGlyph(volatile DC*,TextLogFont*,TextDevFont*,int*,int*,int,int,const unsigned char*,int);
void native_gui_text_StartString(TextLogFont*);
int native_gui_text_DrawString(volatile DC*,int,int,const unsigned char*,int);
int native_gui_text_CharAdvance(TextLogFont*,TextDevFont*,const unsigned char*,int,int);
void native_gui_text_Measure(volatile DC*,TextLogFont*,const unsigned char*,int,TextExtent*);
int native_gui_TextOutLen(int,int,int,const signed char*,int);
int native_gui_text_ISOSubstring(const unsigned char*,int);
int native_gui_text_ISOPosition(const unsigned char*,int);
const unsigned char *native_gui_text_ISONextWord(const unsigned char*,int,T_GUI_WordInfo*);
const unsigned char *native_gui_text_DBCSNextWord(const unsigned char*,int,T_GUI_WordInfo*);
int native_gui_text_GB2312Substring(const unsigned char*,int);
int native_gui_text_GB2312Position(const unsigned char*,int);
int native_gui_text_GBKSubstring(const unsigned char*,int);
int native_gui_text_GBKPosition(const unsigned char*,int);

#endif
