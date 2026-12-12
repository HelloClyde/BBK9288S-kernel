/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_FONT_LIFECYCLE_H
#define NATIVE_GUI_FONT_LIFECYCLE_H
#include "native_gui_text_font.h"
#include "native_runtime.h"
#define FONT_FN(n) __attribute__((section(".c_" #n),used,noinline))
#define FONT_WORD(a) (*(volatile unsigned*)(a))
#define FONT_BYTE(a) (*(volatile unsigned char*)(a))
extern TextCharsetOps *native_gui_font_charsets[2];
extern TextDevFont *native_gui_font_sbc_head,*native_gui_font_mbc_head;
extern int native_gui_font_sbc_count,native_gui_font_mbc_count;
extern TextDevFont *native_gui_font_default_sbc,*native_gui_font_default_mbc;
extern int native_gui_font_count;
extern TextRawFontInfo *native_gui_font_raw_records;
extern TextDevFont *native_gui_font_dev_records;
extern const unsigned char *native_gui_font_bitmaps[15];
extern const signed char *native_gui_font_names[15];
extern TextFontOps native_gui_font_raw_ops;
extern TextLogFont native_gui_font_system_logfont;
extern TextLogFont *native_gui_font_last_hdc_font;
extern unsigned char native_gui_font_last_type;
int native_runtime_toupper(int);
unsigned native_runtime_signed_divide(unsigned,unsigned);
unsigned native_runtime_unsigned_remainder(unsigned,unsigned);
int native_format_digit_character(unsigned);
unsigned native_runtime_isalpha(unsigned);
unsigned native_gui_font_ISOMatches(const unsigned char*);
unsigned native_gui_font_GBKMatches(const unsigned char*);
TextCharsetOps *native_gui_font_FindCharset(const unsigned char*);
unsigned native_gui_font_ParseStyle(const signed char*);
unsigned native_gui_font_ParseNameStyle(const signed char*);
unsigned native_gui_font_Type(const signed char*);
unsigned native_gui_font_NameType(const signed char*);
int native_gui_font_Family(const signed char*,signed char*);
int native_gui_font_Charset(const signed char*,signed char*);
int native_gui_font_CompatibleCharset(const signed char*,signed char*);
int native_gui_font_NameWidth(const signed char*);
int native_gui_font_NameHeight(const signed char*);
int native_gui_font_Abs(int);
int native_gui_font_Strtol(const signed char*,signed char**,int);
int native_gui_font_Atoi(const signed char*);
TextDevFont *native_gui_font_MatchSBC(TextLogFont*);
TextDevFont *native_gui_font_MatchMBC(TextLogFont*);
unsigned native_gui_font_RegisterSBC(TextDevFont*);
unsigned native_gui_font_RegisterMBC(TextDevFont*);
unsigned native_gui_font_InitRawFonts(void);
unsigned native_gui_font_SetDefaultCharset(const unsigned char*);
TextLogFont *native_gui_font_Create(const signed char*,const signed char*,const signed char*,unsigned,int,int);
TextLogFont *native_gui_CreateLogFont(const signed char*,const signed char*,const signed char*,signed char,signed char,signed char,signed char,signed char,signed char,int,int);
TextLogFont *native_gui_CreateLogFontIndirect(TextLogFont*);
void native_gui_DestroyLogFont(TextLogFont*);
TextLogFont *native_gui_SetHdcFont(int,unsigned char);
TextLogFont *native_gui_SelectFont(int,TextLogFont*);
TextLogFont *native_gui_GetSystemFont(void);
int native_gui_font_backend_printf(const char*,...);
#endif
