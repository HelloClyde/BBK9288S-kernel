/* SPDX-License-Identifier: Apache-2.0
 * Text drawing and color lookups shared by native controls. */
#ifndef NATIVE_GUI_TEXT_CALLS_H
#define NATIVE_GUI_TEXT_CALLS_H
int native_gui_TextOutLen(int dc, int x, int y, const signed char *text, int bytes);
unsigned native_gui_GetWindowElementColor(unsigned index);
unsigned native_gui_GetSysPixelIndex(unsigned index);
struct T_GUI_LogFont;
struct T_GUI_LogFont *native_gui_CreateLogFont(const signed char *type,const signed char *family,
        const signed char *charset,signed char weight,signed char slant,signed char set_width,
        signed char spacing,signed char underline,signed char struckout,int size,int rotation);
struct T_GUI_LogFont *native_gui_CreateLogFontIndirect(struct T_GUI_LogFont *font);
void native_gui_DestroyLogFont(struct T_GUI_LogFont *font);
struct T_GUI_LogFont *native_gui_SetHdcFont(int dc,unsigned char font_index);
#endif
