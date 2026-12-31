/* SPDX-License-Identifier: Apache-2.0
 * Fixed ROM records shared by bootstrap, font lookup and the console.
 * The local data generator uses these same types. Existing array order
 * and raw font sizes remain part of the factory ABI.
 */
#ifndef NATIVE_GUI_FONT_ROM_H
#define NATIVE_GUI_FONT_ROM_H
#include "native_gui_rom_data.h"

struct GuiBank_system_names {
    unsigned char colors[6][12];
    unsigned char main_class[12];
    unsigned char empty[4];
    unsigned char iso[4];
    unsigned char part[8];
    unsigned char digit[4];
    unsigned char iso8859[12];
    unsigned char gb[4];
    unsigned char number[8];
    unsigned char gb2312[8];
    unsigned char gbk[4];
    unsigned char rbf[4];
    unsigned char vbf[4];
    unsigned char all[4];
};
extern const struct GuiBank_system_names native_gui_rom_system_names;
_Static_assert(sizeof(native_gui_rom_system_names)==152,"system_names extent");
#define BBK_SYSTEM_NAME(m) (0x209b19cu+offsetof(struct GuiBank_system_names,m))

struct GuiBank_font_names {
    unsigned char gbk12[28];
    unsigned char gbk24[28];
    unsigned char gbk16[28];
    unsigned char ib6[36];
    unsigned char ib12[36];
    unsigned char ib8[36];
    unsigned char i6[32];
    unsigned char i12[36];
    unsigned char i8[32];
    unsigned char b6[32];
    unsigned char b12[36];
    unsigned char b8[32];
    unsigned char regular6[32];
    unsigned char regular12[32];
    unsigned char regular8[32];
    unsigned char rbf[4];
    unsigned char system[8];
    unsigned char charset[4];
    unsigned char library[28];
    unsigned char init_text[32];
    unsigned char vbf_name[4];
    unsigned char rbf_name[4];
};
extern const struct GuiBank_font_names native_gui_rom_font_names;
_Static_assert(sizeof(native_gui_rom_font_names)==572,"font_names extent");
#define BBK_FONT_NAME(m) (0x20ccf7cu+offsetof(struct GuiBank_font_names,m))

struct GuiBank_dialog_labels {
    unsigned char en_about[16];
    unsigned char en_ignore[8];
    unsigned char en_retry[8];
    unsigned char en_abort[8];
    unsigned char en_no[4];
    unsigned char en_yes[4];
    unsigned char en_previous[12];
    unsigned char en_cancel[8];
    unsigned char en_next[8];
    unsigned char en_ok[4];
    unsigned char en_close[8];
    unsigned char en_restore[8];
    unsigned char en_maximize[12];
    unsigned char en_minimize[12];
    unsigned char en_operations[16];
    unsigned char en_end_session[12];
    unsigned char en_close_all[20];
    unsigned char en_refresh[20];
    unsigned char en_start[12];
    unsigned char en_windows[12];
    unsigned char gb_about[12];
    unsigned char gb_ignore[8];
    unsigned char gb_retry[8];
    unsigned char gb_abort[8];
    unsigned char gb_no[4];
    unsigned char gb_yes[4];
    unsigned char gb_previous[8];
    unsigned char gb_cancel[8];
    unsigned char gb_next[8];
    unsigned char gb_ok[8];
    unsigned char gb_close[8];
    unsigned char gb_restore[8];
    unsigned char gb_maximize[8];
    unsigned char gb_minimize[8];
    unsigned char gb_operations[12];
    unsigned char gb_end_session[12];
    unsigned char gb_close_all[16];
    unsigned char gb_refresh[12];
    unsigned char gb_start[8];
    unsigned char gb_windows[8];
    unsigned char bitmap_name[8];
};
extern const struct GuiBank_dialog_labels native_gui_rom_dialog_labels;
_Static_assert(sizeof(native_gui_rom_dialog_labels)==396,"dialog_labels extent");
#define BBK_DIALOG_TEXT(m) (0x20cd204u+offsetof(struct GuiBank_dialog_labels,m))

struct GuiBank_small_icons {
    struct { unsigned char mask[256],pixels[256]; } icons[7];
};
extern const struct GuiBank_small_icons native_gui_rom_small_icons;
_Static_assert(sizeof(native_gui_rom_small_icons)==3584,"small_icons extent");
#define BBK_SMALL_ICON(i,part) (0x20ce22cu+offsetof(struct GuiBank_small_icons,icons[i].part))
#define BBK_RAW_FONT(m) (0x209b234u+offsetof(struct GuiRawFonts,m))
#define BBK_GBK_FONT(m) (0x20d40d0u+offsetof(struct GuiGbkFont,m))
#define BBK_VBF_FONT(m) (0x20cd390u+offsetof(struct GuiVariableFont,m))

_Static_assert(BBK_SYSTEM_NAME(colors[0])==0x209b19cu,"BBK_SYSTEM_NAME(colors[0])");
_Static_assert(BBK_SYSTEM_NAME(colors[1])==0x209b1a8u,"BBK_SYSTEM_NAME(colors[1])");
_Static_assert(BBK_SYSTEM_NAME(colors[2])==0x209b1b4u,"BBK_SYSTEM_NAME(colors[2])");
_Static_assert(BBK_SYSTEM_NAME(colors[3])==0x209b1c0u,"BBK_SYSTEM_NAME(colors[3])");
_Static_assert(BBK_SYSTEM_NAME(colors[4])==0x209b1ccu,"BBK_SYSTEM_NAME(colors[4])");
_Static_assert(BBK_SYSTEM_NAME(colors[5])==0x209b1d8u,"BBK_SYSTEM_NAME(colors[5])");
_Static_assert(BBK_SYSTEM_NAME(main_class)==0x209b1e4u,"BBK_SYSTEM_NAME(main_class)");
_Static_assert(BBK_SYSTEM_NAME(empty)==0x209b1f0u,"BBK_SYSTEM_NAME(empty)");
_Static_assert(BBK_SYSTEM_NAME(iso)==0x209b1f4u,"BBK_SYSTEM_NAME(iso)");
_Static_assert(BBK_SYSTEM_NAME(part)==0x209b1f8u,"BBK_SYSTEM_NAME(part)");
_Static_assert(BBK_SYSTEM_NAME(digit)==0x209b200u,"BBK_SYSTEM_NAME(digit)");
_Static_assert(BBK_SYSTEM_NAME(iso8859)==0x209b204u,"BBK_SYSTEM_NAME(iso8859)");
_Static_assert(BBK_SYSTEM_NAME(gb)==0x209b210u,"BBK_SYSTEM_NAME(gb)");
_Static_assert(BBK_SYSTEM_NAME(number)==0x209b214u,"BBK_SYSTEM_NAME(number)");
_Static_assert(BBK_SYSTEM_NAME(gb2312)==0x209b21cu,"BBK_SYSTEM_NAME(gb2312)");
_Static_assert(BBK_SYSTEM_NAME(gbk)==0x209b224u,"BBK_SYSTEM_NAME(gbk)");
_Static_assert(BBK_SYSTEM_NAME(rbf)==0x209b228u,"BBK_SYSTEM_NAME(rbf)");
_Static_assert(BBK_SYSTEM_NAME(vbf)==0x209b22cu,"BBK_SYSTEM_NAME(vbf)");
_Static_assert(BBK_SYSTEM_NAME(all)==0x209b230u,"BBK_SYSTEM_NAME(all)");
_Static_assert(BBK_FONT_NAME(gbk12)==0x20ccf7cu,"BBK_FONT_NAME(gbk12)");
_Static_assert(BBK_FONT_NAME(gbk24)==0x20ccf98u,"BBK_FONT_NAME(gbk24)");
_Static_assert(BBK_FONT_NAME(gbk16)==0x20ccfb4u,"BBK_FONT_NAME(gbk16)");
_Static_assert(BBK_FONT_NAME(ib6)==0x20ccfd0u,"BBK_FONT_NAME(ib6)");
_Static_assert(BBK_FONT_NAME(ib12)==0x20ccff4u,"BBK_FONT_NAME(ib12)");
_Static_assert(BBK_FONT_NAME(ib8)==0x20cd018u,"BBK_FONT_NAME(ib8)");
_Static_assert(BBK_FONT_NAME(i6)==0x20cd03cu,"BBK_FONT_NAME(i6)");
_Static_assert(BBK_FONT_NAME(i12)==0x20cd05cu,"BBK_FONT_NAME(i12)");
_Static_assert(BBK_FONT_NAME(i8)==0x20cd080u,"BBK_FONT_NAME(i8)");
_Static_assert(BBK_FONT_NAME(b6)==0x20cd0a0u,"BBK_FONT_NAME(b6)");
_Static_assert(BBK_FONT_NAME(b12)==0x20cd0c0u,"BBK_FONT_NAME(b12)");
_Static_assert(BBK_FONT_NAME(b8)==0x20cd0e4u,"BBK_FONT_NAME(b8)");
_Static_assert(BBK_FONT_NAME(regular6)==0x20cd104u,"BBK_FONT_NAME(regular6)");
_Static_assert(BBK_FONT_NAME(regular12)==0x20cd124u,"BBK_FONT_NAME(regular12)");
_Static_assert(BBK_FONT_NAME(regular8)==0x20cd144u,"BBK_FONT_NAME(regular8)");
_Static_assert(BBK_FONT_NAME(rbf)==0x20cd164u,"BBK_FONT_NAME(rbf)");
_Static_assert(BBK_FONT_NAME(system)==0x20cd168u,"BBK_FONT_NAME(system)");
_Static_assert(BBK_FONT_NAME(charset)==0x20cd170u,"BBK_FONT_NAME(charset)");
_Static_assert(BBK_FONT_NAME(library)==0x20cd174u,"BBK_FONT_NAME(library)");
_Static_assert(BBK_FONT_NAME(init_text)==0x20cd190u,"BBK_FONT_NAME(init_text)");
_Static_assert(BBK_FONT_NAME(vbf_name)==0x20cd1b0u,"BBK_FONT_NAME(vbf_name)");
_Static_assert(BBK_FONT_NAME(rbf_name)==0x20cd1b4u,"BBK_FONT_NAME(rbf_name)");
_Static_assert(BBK_DIALOG_TEXT(en_about)==0x20cd204u,"BBK_DIALOG_TEXT(en_about)");
_Static_assert(BBK_DIALOG_TEXT(en_ignore)==0x20cd214u,"BBK_DIALOG_TEXT(en_ignore)");
_Static_assert(BBK_DIALOG_TEXT(en_retry)==0x20cd21cu,"BBK_DIALOG_TEXT(en_retry)");
_Static_assert(BBK_DIALOG_TEXT(en_abort)==0x20cd224u,"BBK_DIALOG_TEXT(en_abort)");
_Static_assert(BBK_DIALOG_TEXT(en_no)==0x20cd22cu,"BBK_DIALOG_TEXT(en_no)");
_Static_assert(BBK_DIALOG_TEXT(en_yes)==0x20cd230u,"BBK_DIALOG_TEXT(en_yes)");
_Static_assert(BBK_DIALOG_TEXT(en_previous)==0x20cd234u,"BBK_DIALOG_TEXT(en_previous)");
_Static_assert(BBK_DIALOG_TEXT(en_cancel)==0x20cd240u,"BBK_DIALOG_TEXT(en_cancel)");
_Static_assert(BBK_DIALOG_TEXT(en_next)==0x20cd248u,"BBK_DIALOG_TEXT(en_next)");
_Static_assert(BBK_DIALOG_TEXT(en_ok)==0x20cd250u,"BBK_DIALOG_TEXT(en_ok)");
_Static_assert(BBK_DIALOG_TEXT(en_close)==0x20cd254u,"BBK_DIALOG_TEXT(en_close)");
_Static_assert(BBK_DIALOG_TEXT(en_restore)==0x20cd25cu,"BBK_DIALOG_TEXT(en_restore)");
_Static_assert(BBK_DIALOG_TEXT(en_maximize)==0x20cd264u,"BBK_DIALOG_TEXT(en_maximize)");
_Static_assert(BBK_DIALOG_TEXT(en_minimize)==0x20cd270u,"BBK_DIALOG_TEXT(en_minimize)");
_Static_assert(BBK_DIALOG_TEXT(en_operations)==0x20cd27cu,"BBK_DIALOG_TEXT(en_operations)");
_Static_assert(BBK_DIALOG_TEXT(en_end_session)==0x20cd28cu,"BBK_DIALOG_TEXT(en_end_session)");
_Static_assert(BBK_DIALOG_TEXT(en_close_all)==0x20cd298u,"BBK_DIALOG_TEXT(en_close_all)");
_Static_assert(BBK_DIALOG_TEXT(en_refresh)==0x20cd2acu,"BBK_DIALOG_TEXT(en_refresh)");
_Static_assert(BBK_DIALOG_TEXT(en_start)==0x20cd2c0u,"BBK_DIALOG_TEXT(en_start)");
_Static_assert(BBK_DIALOG_TEXT(en_windows)==0x20cd2ccu,"BBK_DIALOG_TEXT(en_windows)");
_Static_assert(BBK_DIALOG_TEXT(gb_about)==0x20cd2d8u,"BBK_DIALOG_TEXT(gb_about)");
_Static_assert(BBK_DIALOG_TEXT(gb_ignore)==0x20cd2e4u,"BBK_DIALOG_TEXT(gb_ignore)");
_Static_assert(BBK_DIALOG_TEXT(gb_retry)==0x20cd2ecu,"BBK_DIALOG_TEXT(gb_retry)");
_Static_assert(BBK_DIALOG_TEXT(gb_abort)==0x20cd2f4u,"BBK_DIALOG_TEXT(gb_abort)");
_Static_assert(BBK_DIALOG_TEXT(gb_no)==0x20cd2fcu,"BBK_DIALOG_TEXT(gb_no)");
_Static_assert(BBK_DIALOG_TEXT(gb_yes)==0x20cd300u,"BBK_DIALOG_TEXT(gb_yes)");
_Static_assert(BBK_DIALOG_TEXT(gb_previous)==0x20cd304u,"BBK_DIALOG_TEXT(gb_previous)");
_Static_assert(BBK_DIALOG_TEXT(gb_cancel)==0x20cd30cu,"BBK_DIALOG_TEXT(gb_cancel)");
_Static_assert(BBK_DIALOG_TEXT(gb_next)==0x20cd314u,"BBK_DIALOG_TEXT(gb_next)");
_Static_assert(BBK_DIALOG_TEXT(gb_ok)==0x20cd31cu,"BBK_DIALOG_TEXT(gb_ok)");
_Static_assert(BBK_DIALOG_TEXT(gb_close)==0x20cd324u,"BBK_DIALOG_TEXT(gb_close)");
_Static_assert(BBK_DIALOG_TEXT(gb_restore)==0x20cd32cu,"BBK_DIALOG_TEXT(gb_restore)");
_Static_assert(BBK_DIALOG_TEXT(gb_maximize)==0x20cd334u,"BBK_DIALOG_TEXT(gb_maximize)");
_Static_assert(BBK_DIALOG_TEXT(gb_minimize)==0x20cd33cu,"BBK_DIALOG_TEXT(gb_minimize)");
_Static_assert(BBK_DIALOG_TEXT(gb_operations)==0x20cd344u,"BBK_DIALOG_TEXT(gb_operations)");
_Static_assert(BBK_DIALOG_TEXT(gb_end_session)==0x20cd350u,"BBK_DIALOG_TEXT(gb_end_session)");
_Static_assert(BBK_DIALOG_TEXT(gb_close_all)==0x20cd35cu,"BBK_DIALOG_TEXT(gb_close_all)");
_Static_assert(BBK_DIALOG_TEXT(gb_refresh)==0x20cd36cu,"BBK_DIALOG_TEXT(gb_refresh)");
_Static_assert(BBK_DIALOG_TEXT(gb_start)==0x20cd378u,"BBK_DIALOG_TEXT(gb_start)");
_Static_assert(BBK_DIALOG_TEXT(gb_windows)==0x20cd380u,"BBK_DIALOG_TEXT(gb_windows)");
_Static_assert(BBK_DIALOG_TEXT(bitmap_name)==0x20cd388u,"BBK_DIALOG_TEXT(bitmap_name)");
_Static_assert(BBK_SMALL_ICON(0,mask)==0x20ce22cu,"BBK_SMALL_ICON(0,mask)");
_Static_assert(BBK_SMALL_ICON(0,pixels)==0x20ce32cu,"BBK_SMALL_ICON(0,pixels)");
_Static_assert(BBK_SMALL_ICON(1,mask)==0x20ce42cu,"BBK_SMALL_ICON(1,mask)");
_Static_assert(BBK_SMALL_ICON(1,pixels)==0x20ce52cu,"BBK_SMALL_ICON(1,pixels)");
_Static_assert(BBK_SMALL_ICON(2,mask)==0x20ce62cu,"BBK_SMALL_ICON(2,mask)");
_Static_assert(BBK_SMALL_ICON(2,pixels)==0x20ce72cu,"BBK_SMALL_ICON(2,pixels)");
_Static_assert(BBK_SMALL_ICON(3,mask)==0x20ce82cu,"BBK_SMALL_ICON(3,mask)");
_Static_assert(BBK_SMALL_ICON(3,pixels)==0x20ce92cu,"BBK_SMALL_ICON(3,pixels)");
_Static_assert(BBK_SMALL_ICON(4,mask)==0x20cea2cu,"BBK_SMALL_ICON(4,mask)");
_Static_assert(BBK_SMALL_ICON(4,pixels)==0x20ceb2cu,"BBK_SMALL_ICON(4,pixels)");
_Static_assert(BBK_SMALL_ICON(5,mask)==0x20cec2cu,"BBK_SMALL_ICON(5,mask)");
_Static_assert(BBK_SMALL_ICON(5,pixels)==0x20ced2cu,"BBK_SMALL_ICON(5,pixels)");
_Static_assert(BBK_SMALL_ICON(6,mask)==0x20cee2cu,"BBK_SMALL_ICON(6,mask)");
_Static_assert(BBK_SMALL_ICON(6,pixels)==0x20cef2cu,"BBK_SMALL_ICON(6,pixels)");
_Static_assert(BBK_RAW_FONT(narrow_12x24)==0x209b234u,"BBK_RAW_FONT(narrow_12x24)");
_Static_assert(BBK_RAW_FONT(alternate_12x24)==0x209ca04u,"BBK_RAW_FONT(alternate_12x24)");
_Static_assert(BBK_RAW_FONT(narrow_8x16)==0x209e1d4u,"BBK_RAW_FONT(narrow_8x16)");
_Static_assert(BBK_RAW_FONT(alternate_8x16)==0x209e9c4u,"BBK_RAW_FONT(alternate_8x16)");
_Static_assert(BBK_RAW_FONT(narrow_6x12)==0x209f9c4u,"BBK_RAW_FONT(narrow_6x12)");
_Static_assert(BBK_RAW_FONT(alternate_6x12)==0x209ffb8u,"BBK_RAW_FONT(alternate_6x12)");
_Static_assert(BBK_GBK_FONT(glyph)==0x20d40d0u,"BBK_GBK_FONT(glyph)");
_Static_assert(BBK_VBF_FONT(descriptor)==0x20ce1e0u,"BBK_VBF_FONT(descriptor)");
#endif
