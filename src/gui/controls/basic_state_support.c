/* Tightly consumed DC/window state and coordinate services. */
#include "native_window_fields.h"
#include "basic_controls_abi.h"
FN(native_gui_SetBkColor)
u32 native_gui_SetBkColor(int handle,u32 color)
{u32 dc=(u32)handle;if(!dc)dc=(u32)&native_gui_screen_dc;u32 old=W32(dc,BBK_DC_AT(background));W32(dc,BBK_DC_AT(background))=color;return old;}
FN(native_gui_SetPenColor)
u32 native_gui_SetPenColor(int handle,u32 color)
{u32 dc=(u32)handle;if(!dc)dc=(u32)&native_gui_screen_dc;u32 old=W32(dc,BBK_DC_AT(pen_colour));W32(dc,BBK_DC_AT(pen_colour))=color;return old;}
FN(native_gui_GetSystemFont)
struct T_GUI_LogFont *native_gui_GetSystemFont(void){return (struct T_GUI_LogFont*)&native_gui_font_system_logfont;}
FN(native_gui_SetWindowBkColor)
u32 native_gui_SetWindowBkColor(u32 window,u32 color)
{if(!window || RAW16(GUI_WINDOW_ADDR(window,tag))!=DESKTOP_WINDOW_TAG)return 0xffffffffu;u32 old=GUI_WINDOW_WORD(window,background);GUI_WINDOW_WORD(window,background)=color;return old;}
FN(native_gui_ScreenToClient)
void native_gui_ScreenToClient(int handle,int *px,int *py)
{
    u32 window=(u32)handle;
    volatile int *x=px,*y=py;
    if(!window || RAW16(GUI_WINDOW_ADDR(window,tag))!=DESKTOP_WINDOW_TAG)return;
    do{*x=sub32(*x,(int)GUI_WINDOW_WORD(window,client.left));*y=sub32(*y,(int)GUI_WINDOW_WORD(window,client.top));window=GUI_WINDOW_WORD(window,parent);}while(window);
}
FN(native_gui_SetWindowCaption)
unsigned native_gui_SetWindowCaption(u32 window,u32 text)
{
    if(!window)return 0;unsigned kind=RAW16(GUI_WINDOW_ADDR(window,kind));
    if(kind==DESKTOP_MAIN_KIND)return native_gui_SetWindowText(window,text);
    if(kind!=DESKTOP_CONTROL_KIND)return 0;
    u32 old=GUI_WINDOW_WORD(window,caption);if(old){native_gui_caption_free(old);GUI_WINDOW_WORD(window,caption)=0;}
    if(text){unsigned length=native_runtime_strlen(text);u32 caption=native_gui_caption_alloc((int)length);GUI_WINDOW_WORD(window,caption)=caption;native_runtime_strcpy(caption,text);}
    return 1;
}
FN(native_gui_LPtoSP)
void native_gui_LPtoSP(u32 dc,volatile int *point)
{
    if(!dc || dc==(u32)&native_gui_screen_dc)return;
    if(!W32(dc,BBK_DC_AT(map_mode))){
        point[0]=add32(point[0],(int)W32(dc,BBK_DC_AT(bounds.left)));point[1]=add32(point[1],(int)W32(dc,BBK_DC_AT(bounds.top)));return;
    }
    unsigned product=(unsigned)sub32(point[0],(int)W32(dc,BBK_DC_AT(logical_x)))*W32(dc,BBK_DC_AT(viewport_width));
    u32 quotient=native_runtime_map_divide(product,W32(dc,BBK_DC_AT(logical_width)));
    point[0]=add32(add32((int)quotient,(int)W32(dc,BBK_DC_AT(bounds.left))),(int)W32(dc,BBK_DC_AT(viewport_x)));
    product=(unsigned)sub32(point[1],(int)W32(dc,BBK_DC_AT(logical_y)))*W32(dc,BBK_DC_AT(viewport_height));
    quotient=native_runtime_map_divide(product,W32(dc,BBK_DC_AT(logical_height)));
    point[1]=add32(add32((int)quotient,(int)W32(dc,BBK_DC_AT(bounds.top))),(int)W32(dc,BBK_DC_AT(viewport_y)));
}

/* Existing GUI initialization owns all writes, including cold startup. */
__attribute__((used,aligned(4),section(".bss.native_gui_static_saved_color")))
__typeof__(native_gui_static_saved_color) native_gui_static_saved_color;
_Static_assert(sizeof(native_gui_static_saved_color)==4,"native_gui_static_saved_color RAM extent");
__attribute__((used,aligned(1),section(".bss.native_gui_static_transparent")))
__typeof__(native_gui_static_transparent) native_gui_static_transparent;
_Static_assert(sizeof(native_gui_static_transparent)==1,"native_gui_static_transparent RAM extent");
__attribute__((used,aligned(1),section(".bss.native_gui_static_capture_first")))
__typeof__(native_gui_static_capture_first) native_gui_static_capture_first;
_Static_assert(sizeof(native_gui_static_capture_first)==1,"native_gui_static_capture_first RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_static_saved_background")))
__typeof__(native_gui_static_saved_background) native_gui_static_saved_background;
_Static_assert(sizeof(native_gui_static_saved_background)==4,"native_gui_static_saved_background RAM extent");
