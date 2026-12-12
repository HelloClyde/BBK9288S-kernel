/* SPDX-License-Identifier: Apache-2.0 - factory progress range/render/lifetime. */
#include "native_gui_progressbar.h"
#include "native_gui_frames.h"
#include "native_gui_fillbox.h"
#include "native_runtime_soft.h"
#include "native_runtime_console.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
static int quotient(unsigned long long pair){return (int)(unsigned)(pair>>32);}
static int remainder(unsigned long long pair){return (int)(unsigned)pair;}
static unsigned long long unsigned_double(unsigned value)
{
    unsigned long long result=native_soft_int_to_double((int)value);
    if((int)value<0)result=native_soft_double_add(result,0x41f0000000000000ull);
    return result;
}
FN(native_gui_progressbar_Paint)
void native_gui_progressbar_Paint(unsigned hwnd,int dc,volatile NativeProgressData *data,unsigned vertical)
{
    unsigned range=data->maximum-data->minimum;
    if(!range)return;
    int unit=range<=5?1:5;
    Rect rectangle;native_gui_GetClientRect(hwnd,(unsigned*)&rectangle);
    int x=add32(rectangle.left,2),y=add32(rectangle.top,2);
    int width=sub32(sub32(rectangle.right,rectangle.left),3);
    int height=sub32(sub32(rectangle.bottom,rectangle.top),3);
    int total=quotient(native_runtime_QuotRemPair((int)(data->maximum-data->minimum),unit));
    int complete=quotient(native_runtime_QuotRemPair((int)(data->position-data->minimum),unit));
    unsigned long long division=native_runtime_QuotRemPair(vertical?height:width,total);
    int step=quotient(division),extra=remainder(division);
    native_gui_SetBrushColor((unsigned)dc,native_gui_GetSysPixelIndex(15));
    native_gui_FillBox(dc,x,y,width,height);
    native_gui_SetBrushColor((unsigned)dc,native_gui_GetSysPixelIndex(16));
    if(step>3){
        int cursor=add32(vertical?y:x,1);
        int edge=add32(vertical?y:x,vertical?height:width);
        for(int index=0;index<complete;++index){
            if(add32(cursor,step)>edge)step=sub32(edge,cursor);
            if(vertical)native_gui_FillBox(dc,add32(x,1),cursor,sub32(width,2),sub32(step,1));
            else native_gui_FillBox(dc,cursor,add32(y,1),sub32(step,1),sub32(height,2));
            cursor=add32(cursor,step);
            if(extra>0){cursor=add32(cursor,1);extra=sub32(extra,1);}
        }
    }else{
        unsigned long long done=unsigned_double((unsigned)complete);
        unsigned long long count=unsigned_double((unsigned)total);
        unsigned long long fraction=native_soft_double_div(done,count);
        native_gui_SetBrushColor((unsigned)dc,native_gui_GetSysPixelIndex(9));
        unsigned long long extent=native_soft_int_to_double(vertical?height:width);
        int filled=native_soft_double_to_int(native_soft_double_mul(extent,fraction));
        if(vertical)native_gui_FillBox(dc,add32(x,1),y,sub32(width,2),filled);
        else native_gui_FillBox(dc,x,add32(y,1),filled,sub32(height,2));
    }
}
FN(native_gui_progressbar_ClampNotify)
void native_gui_progressbar_ClampNotify(unsigned window,volatile NativeProgressData *data,unsigned notify)
{
    if(data->position>data->maximum){
        if(notify){
            unsigned parent=native_gui_GetParent(window);
            unsigned id=*(volatile unsigned short*)(window+124);
            native_gui_SendNotifyMessage(parent,0x120,id|0x10000,window);
        }
        data->position=data->maximum;
    }
    if(data->position<data->minimum){
        if(notify){
            unsigned parent=native_gui_GetParent(window);
            unsigned id=*(volatile unsigned short*)(window+124);
            native_gui_SendNotifyMessage(parent,0x120,id|0x20000,window);
        }
        data->position=data->minimum;
    }
}
FN(native_gui_progressbar_proc)
int native_gui_progressbar_proc(int hwnd,int message,unsigned wp,unsigned lp)
{
    unsigned window=native_gui_internal_ControlByKind((unsigned)hwnd);
    volatile NativeProgressData *data=(volatile NativeProgressData*)W32(window,112);
    switch((unsigned)message){
    case 0x60:
        data=(volatile NativeProgressData*)native_runtime_malloc(16);
        if(!data){native_runtime_fprintf(native_console_stderr,(const char*)0x2099a3c);return -2;}
        data->maximum=100;data->minimum=0;data->position=0;data->step=10;
        W32(window,112)=(unsigned)data;
        break;
    case 0x64:native_runtime_free((unsigned)data);break;
    case 0xb0:case 0xb2:return 0;
    case 0x122:return 0x1000;
    case 0x132:case 0x133:case 0x134:return -1;
    case 0xb1:{
        Rect rectangle;native_gui_GetClientRect((unsigned)hwnd,(unsigned*)&rectangle);
        volatile DC *context=native_gui_BeginPaint((unsigned)hwnd);
        volatile DC *actual=context?context:&native_gui_screen_dc;
        native_gui_gal_output->bits_fn((struct T_GAL_GraphicContext*)actual->gc);
        native_gui_Draw3DDownFrame((int)context,rectangle.left,rectangle.top,rectangle.right,rectangle.bottom,-1);
        native_gui_progressbar_Paint((unsigned)hwnd,(int)context,data,W32(window,36)&2);
        native_gui_EndPaint((unsigned)hwnd,context);
        break;
    }
    case 0xf0a0:
        data->minimum=wp<lp?wp:lp;data->maximum=wp>=lp?wp:lp;
        if(data->position>data->maximum)data->position=data->maximum;
        if(data->position<data->minimum)data->position=data->minimum;
        break;
    case 0xf0a1:data->step=wp;break;
    case 0xf0a2:
        if(data->position==wp)break;
        data->position=wp;goto update;
    case 0xf0a3:
        if(!wp)break;
        data->position+=wp;goto update;
    case 0xf0a4:
        if(!data->step)break;
        data->position+=data->step;
    update:
        native_gui_progressbar_ClampNotify(window,data,W32(window,36)&1);
        native_gui_InvalidateRect((unsigned)hwnd,0,0);
        break;
    }
    return native_gui_DefaultControlProc(hwnd,message,wp,lp);
}
