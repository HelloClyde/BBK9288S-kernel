/* SPDX-License-Identifier: Apache-2.0 - native system text extent state. */
#include "native_gui_menu_support.h"
#include "native_gui_system_font_metrics.h"
#include "native_gui_font_lifecycle.h"
#include "native_runtime_integer.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
static int add(int a,int b){return(int)((unsigned)a+(unsigned)b);}
FN(native_gui_GetSysCCharWidth)
int native_gui_GetSysCCharWidth(void)
{return native_gui_font_NameWidth((const signed char*)native_gui_font_system_logfont.mbc_devfont);}
FN(native_gui_GetSysTabbedTextExtent)
void native_gui_GetSysTabbedTextExtent(const signed char *text,T_GUI_Extent *size)
{
    int x=0,y=0;size->cx=0;size->cy=0;
    for(;*text;++text){
        switch((unsigned char)*text){
        case 7:continue;
        case 8:x=add(x,(int)(0u-(unsigned)native_gui_GetSysCharWidth()));if(x<0)x=0;continue;
        case 9:{
            int divisor=native_gui_GetSysCharWidth(),width=native_gui_GetSysCharWidth();
            int q=(int)native_runtime_map_divide((unsigned)x,(unsigned)divisor);
            int multiple=(q<0?add(q,7):q)&~7;
            unsigned columns=(unsigned)8-((unsigned)q-(unsigned)multiple);
            x=add(x,(int)(columns*(unsigned)width));break;
        }
        case 10:case 11:
            y=add(y,native_gui_GetSysCharHeight());if(y>size->cy)size->cy=y;continue;
        case 13:x=0;continue;
        default:
            if(((unsigned char)text[0]&128u)&&((unsigned char)text[1]&128u)){
                ++text;x=add(x,native_gui_GetSysCCharWidth());
            }else x=add(x,native_gui_GetSysCharWidth());
        }
        if(x>size->cx)size->cx=x;
    }
}
