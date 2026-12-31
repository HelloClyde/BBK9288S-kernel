/* SPDX-License-Identifier: Apache-2.0 - shared SDK text services used by Toolbar. */
#include "native_gui_toolbar.h"
#include "native_gui_text_font.h"
_Static_assert(sizeof(T_GUI_Extent)==8&&offsetof(T_GUI_Extent,cx)==0&&offsetof(T_GUI_Extent,cy)==4,"SDK extent8");
TEXT_FN(native_gui_GetTextExtent)
void native_gui_GetTextExtent(int handle,const signed char *text,int length,T_GUI_Extent *output)
{
    volatile DC *dc=handle?(volatile DC*)(unsigned)handle:&native_gui_screen_dc;
    if(length<0)length=(int)native_runtime_strlen((unsigned)text);
    TextExtent measured;
    native_gui_text_Measure(dc,(TextLogFont*)D32(dc,BBK_DC_AT(font)),(const unsigned char*)text,length,&measured);
    output->cx=measured.width;output->cy=measured.height;
}
TEXT_FN(native_gui_DisabledTextOut)
void native_gui_DisabledTextOut(int dc,int x,int y,const signed char *text)
{
    native_gui_SetBkMode((unsigned)dc,1);
    native_gui_SetTextColor((unsigned)dc,native_gui_GetWindowElementColor(29));
    native_gui_TextOutLen(dc,(int)((unsigned)x+1),(int)((unsigned)y+1),text,-1);
    native_gui_SetTextColor((unsigned)dc,native_gui_GetWindowElementColor(31));
    native_gui_TextOutLen(dc,x,y,text,-1);
}
