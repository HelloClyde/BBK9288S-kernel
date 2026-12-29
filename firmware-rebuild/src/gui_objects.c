/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_objects.h"
#include "native_gui_font_lifecycle.h"
#undef FN
_Static_assert(offsetof(TextLogFont,size)==56 && sizeof(((TextLogFont*)0)->size)==4,
               "FontHeight reads the signed logical font size");
#define FN(name) __attribute__((section(".c_native_gui_" #name)))
#define WINDOW(a) ((volatile native_gui_window_fields*)(a))
#define DC(a) ((volatile struct NativeGuiDcPrefix*)(a))
#define VALID(a) ((a) && WINDOW(a)->tag==DESKTOP_WINDOW_TAG)
#include "native_gui_rectangles.h"
extern volatile native_u32 native_gui_fb_shadow_enabled;

FN(IsWindow) unsigned native_gui_IsWindow(int a){return VALID(a)?1:0;}
FN(IsWindowEnabled) unsigned native_gui_IsWindowEnabled(int a){return ((WINDOW(a)->style>>26)^1)&1;}
FN(GetWindowBkColor) unsigned native_gui_GetWindowBkColor(native_addr32 a){return VALID(a)?WINDOW(a)->background:~0u;}
FN(GetWindowStyle) unsigned native_gui_GetWindowStyle(native_addr32 a){return VALID(a)?WINDOW(a)->style:0;}
FN(GetWindowExStyle) unsigned native_gui_GetWindowExStyle(native_addr32 a){return VALID(a)?WINDOW(a)->exstyle:0;}
FN(GetWindowCaption) unsigned native_gui_GetWindowCaption(native_addr32 a){return VALID(a)?WINDOW(a)->caption:0;}
FN(GetWindowCallbackProc) native_proc4 native_gui_GetWindowCallbackProc(int sdk_a){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    native_addr32 a=(native_addr32)sdk_a;
return VALID(a)?WINDOW(a)->callback:0;}
FN(SetWindowCallbackProc) native_proc4 native_gui_SetWindowCallbackProc(int sdk_a,native_proc4 p){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    native_addr32 a=(native_addr32)sdk_a;

    if(!VALID(a))return 0;
    native_proc4 old=WINDOW(a)->callback;
    if(p)WINDOW(a)->callback=p;
    return old;
}
FN(GetWindowRect) unsigned native_gui_GetWindowRect(native_addr32 a,native_u32 *r){
    if(!VALID(a))return 0;
    r[0]=WINDOW(a)->outer[0];r[1]=WINDOW(a)->outer[1];
    r[2]=WINDOW(a)->outer[2];r[3]=WINDOW(a)->outer[3];return 1;
}
FN(GetClientRect) unsigned native_gui_GetClientRect(native_addr32 a,native_u32 *r){
    if(!a){r[0]=native_gui_desktop_outer.left;r[1]=native_gui_desktop_outer.top;
        r[2]=native_gui_desktop_outer.right;r[3]=native_gui_desktop_outer.bottom;return 1;}
    if(WINDOW(a)->tag!=DESKTOP_WINDOW_TAG)return 0;
    r[1]=0;r[0]=0;r[2]=WINDOW(a)->client[2]-WINDOW(a)->client[0];
    r[3]=WINDOW(a)->client[3]-WINDOW(a)->client[1];return 1;
}
FN(GetDlgItem) unsigned native_gui_GetDlgItem(native_addr32 a,unsigned id){
    native_addr32 child=WINDOW(a)->first_child;
    while(child){if(WINDOW(child)->id==id)return child;child=WINDOW(child)->next_sibling;}
    return 0;
}
FN(GetPrivateClientDC) unsigned native_gui_GetPrivateClientDC(native_addr32 a){return WINDOW(a)->private_dc;}
FN(GetDesktopRect) void native_gui_GetDesktopRect(native_u32 *l,native_u32 *t,native_u32 *r,native_u32 *b){
    *l=native_gui_visible_desktop.left;*t=native_gui_visible_desktop.top;*r=native_gui_visible_desktop.right;
    *b=native_gui_visible_desktop.bottom;
}
FN(CheckInstantPaint) unsigned native_gui_CheckInstantPaint(void){return native_gui_fb_shadow_enabled;}
FN(SetBkMode) unsigned native_gui_SetBkMode(native_addr32 a,unsigned v){
    if(!a)a=(native_addr32)&native_gui_screen_dc;
    unsigned old=DC(a)->fields.background_mode;DC(a)->fields.background_mode=v;return old;
}
FN(SetTextColor) unsigned native_gui_SetTextColor(native_addr32 a,unsigned v){
    if(!a)a=(native_addr32)&native_gui_screen_dc;
    unsigned old=DC(a)->fields.text_colour;DC(a)->fields.text_colour=v;return old;
}
FN(SetBrushColor) unsigned native_gui_SetBrushColor(native_addr32 a,unsigned v){
    if(!a)a=(native_addr32)&native_gui_screen_dc;
    unsigned old=DC(a)->fields.brush_colour;DC(a)->fields.brush_colour=v;return old;
}
FN(SelectFont) struct T_GUI_LogFont *native_gui_SelectFont(int hdc,struct T_GUI_LogFont *logfont){
    native_addr32 a=(unsigned)hdc,font=(unsigned)logfont;
    if(!a)a=(native_addr32)&native_gui_screen_dc;
    native_addr32 old=DC(a)->fields.font;
    DC(a)->fields.font=font?font:(native_addr32)&native_gui_font_system_logfont;return (struct T_GUI_LogFont*)old;
}
FN(FontHeight) unsigned native_gui_FontHeight(native_addr32 a){
    if(!a)a=(native_addr32)&native_gui_screen_dc;
    volatile TextLogFont *font=(volatile TextLogFont*)DC(a)->fields.font;
    return (unsigned)font->size;
}
