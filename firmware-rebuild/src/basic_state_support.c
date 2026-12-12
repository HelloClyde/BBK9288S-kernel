/* Tightly consumed DC/window state and coordinate services. */
#include "basic_controls_abi.h"
u32 native_gui_backend_BasicSetMainCaption(u32,u32);
FN(native_gui_SetBkColor)
u32 native_gui_SetBkColor(u32 dc,u32 color)
{if(!dc)dc=(u32)&native_gui_screen_dc;u32 old=W32(dc,20);W32(dc,20)=color;return old;}
FN(native_gui_SetPenColor)
u32 native_gui_SetPenColor(u32 dc,u32 color)
{if(!dc)dc=(u32)&native_gui_screen_dc;u32 old=W32(dc,48);W32(dc,48)=color;return old;}
FN(native_gui_GetSystemFont)
struct T_GUI_LogFont *native_gui_GetSystemFont(void){return (struct T_GUI_LogFont*)native_gui_default_font;}
FN(native_gui_SetWindowBkColor)
u32 native_gui_SetWindowBkColor(u32 window,u32 color)
{if(!window || RAW16(window)!=1)return 0xffffffffu;u32 old=W32(window,44);W32(window,44)=color;return old;}
FN(native_gui_ScreenToClient)
void native_gui_ScreenToClient(u32 window,volatile int *x,volatile int *y)
{
    if(!window || RAW16(window)!=1)return;
    do{*x=sub32(*x,(int)W32(window,20));*y=sub32(*y,(int)W32(window,24));window=W32(window,188);}while(window);
}
FN(native_gui_SetWindowCaption)
unsigned native_gui_SetWindowCaption(u32 window,u32 text)
{
    if(!window)return 0;unsigned kind=RAW16(window+2);
    if(kind==0x11)return native_gui_backend_BasicSetMainCaption(window,text);
    if(kind!=0x12)return 0;
    u32 old=W32(window,120);if(old){native_gui_caption_free(old);W32(window,120)=0;}
    if(text){unsigned length=native_runtime_strlen(text);u32 caption=native_gui_caption_alloc((int)length);W32(window,120)=caption;native_runtime_strcpy(caption,text);}
    return 1;
}
FN(native_gui_LPtoSP)
void native_gui_LPtoSP(u32 dc,volatile int *point)
{
    if(!dc || dc==(u32)&native_gui_screen_dc)return;
    if(!W32(dc,112)){
        point[0]=add32(point[0],(int)W32(dc,64));point[1]=add32(point[1],(int)W32(dc,68));return;
    }
    unsigned product=(unsigned)sub32(point[0],(int)W32(dc,132))*W32(dc,124);
    u32 quotient=native_runtime_map_divide(product,W32(dc,140));
    point[0]=add32(add32((int)quotient,(int)W32(dc,64)),(int)W32(dc,116));
    product=(unsigned)sub32(point[1],(int)W32(dc,136))*W32(dc,128);
    quotient=native_runtime_map_divide(product,W32(dc,144));
    point[1]=add32(add32((int)quotient,(int)W32(dc,68)),(int)W32(dc,120));
}
