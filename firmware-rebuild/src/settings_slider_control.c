/* SPDX-License-Identifier: Apache-2.0
 * SLIDERCTRL registration, painting and keyboard/capture notification flow. */
#include "settings_slider_abi.h"
#include "basic_controls_abi.h"
unsigned native_gui_RegisterWindowClass(unsigned);
unsigned native_gui_GetParent(unsigned);
unsigned native_gui_SetCapture(unsigned);
#include "native_gui_image_area.h"
static inline void native_gui_backend_DrawBitmap(unsigned a0,int a1,int a2,int a3,int a4,unsigned a5)
{native_gui_PutImageArea((int)a0,(int)a1,(int)a2,(int)a3,(int)a4,(unsigned char*)a5);}
void native_gui_backend_FillBox(int,int,int,int,int);
void native_gui_backend_DrawBoxRaised(int,int,int,int,int,int);
static unsigned half(unsigned a){return (unsigned)((int)(a+(a>>31))>>1);}
static void invalidate(unsigned w){native_gui_InvalidateRect(w,0,1);}
static void notify(unsigned window,unsigned a,unsigned code)
{
    unsigned parent=native_gui_GetParent(window);
    native_gui_SendMessage(parent,0x42,(SW(a,28)<<16)|code,SW(a,24));
}
static void position_thumb(unsigned a,unsigned value)
{
    unsigned width=SW(a,96)-SW(a,88);
    unsigned position=native_runtime_map_divide((value-SW(a,44))*SW(a,52),SW(a,48));
    SW(a,28)=value;SW(a,88)=position+4;SW(a,96)=position+width+4;
}

FN(native_settings_SliderPaint)
void native_settings_SliderPaint(unsigned window,unsigned dc)
{
    unsigned a=native_gui_GetWindowAdditionalData(window);
    if(SW(a,12)){
        unsigned left=SW(a,72),right=SW(a,80),bottom=SW(a,84),top=SW(a,76);
        native_gui_backend_DrawBitmap(dc,(int)SW(a,72),(int)SW(a,76),
            (int)(right-left),(int)(bottom-top),SW(a,12));
    }else{
        unsigned r[4];native_gui_GetClientRect(window,r);
        native_gui_SetBrushColor(dc,native_gui_GetSysPixelIndex(8));
        native_gui_backend_FillBox((int)(dc),(int)((int)r[0]),(int)((int)r[1]),(int)((int)r[2]),(int)((int)r[3]));
        native_gui_backend_DrawBoxRaised(dc,(int)SW(a,72),(int)SW(a,76),
            (int)SW(a,80),(int)SW(a,84),-1);
    }
    unsigned bitmap=SW(a,8)?SW(a,20):SW(a,16);
    if(!bitmap)bitmap=SW(a,8)?0x22109fc:0x22109d4;
    unsigned left=SW(a,88),right=SW(a,96),bottom=SW(a,100),top=SW(a,92);
    native_gui_backend_DrawBitmap(dc,(int)SW(a,88),(int)SW(a,92),
        (int)(right-left),(int)(bottom-top),bitmap);
}

FN(native_settings_SliderKey)
void native_settings_SliderKey(unsigned window,unsigned key)
{
    unsigned a=native_gui_GetWindowAdditionalData(window),changed=0,code=0;
    if(key==0x6a){
        unsigned old=SW(a,28),value=old+SW(a,32);SW(a,28)=value;
        unsigned maximum=SW(a,40);if((int)value>(int)maximum)SW(a,28)=maximum;
        changed=SW(a,28)!=old;code=4;
    }else if(key==0x69){
        unsigned old=SW(a,28),value=old-SW(a,32);SW(a,28)=value;
        unsigned minimum=SW(a,44);if((int)value<(int)minimum)SW(a,28)=minimum;
        changed=SW(a,28)!=old;code=3;
    }
    if(!changed)return;
    unsigned oldleft=SW(a,88),width=SW(a,96)-oldleft;
    unsigned position=native_runtime_map_divide((SW(a,28)-SW(a,44))*SW(a,52),SW(a,48));
    SW(a,88)=position+4;SW(a,96)=position+width+4;
    notify(window,a,code);
    if(oldleft!=SW(a,88))invalidate(window);
}

FN(native_settings_SliderDown)
void native_settings_SliderDown(unsigned window,unsigned x,unsigned y)
{
    unsigned a=native_gui_GetWindowAdditionalData(window);
    if(native_gui_PtInRect((const volatile Rect *)&SW(a,88),(int)x,(int)y)){
        native_gui_SetCapture(window);SW(a,8)=1;invalidate(window);return;
    }
    if(!SW(a,104))return;
    unsigned width=SW(a,96)-SW(a,88),travel=SW(a,52);
    if((int)x>(int)(width+4+travel)||(int)x<=3)return;
    unsigned value=native_runtime_map_divide((x-(half(width)+4))*SW(a,48),travel)+SW(a,44);
    unsigned maximum=SW(a,40);if((int)value>(int)maximum)value=maximum;
    unsigned minimum=SW(a,44);if((int)value<(int)minimum)value=minimum;
    if(value==SW(a,28))return;
    unsigned oldleft=SW(a,88);position_thumb(a,value);
    notify(window,a,11);
    if(oldleft!=SW(a,88))invalidate(window);
}

FN(native_settings_SliderMove)
void native_settings_SliderMove(unsigned window,unsigned x,unsigned y)
{
    unsigned a=native_gui_GetWindowAdditionalData(window);
    if(!SW(a,8))return;
    int cx=(int)x,cy=(int)y;native_gui_ScreenToClient(window,&cx,&cy);x=(unsigned)cx;
    unsigned width=SW(a,96)-SW(a,88),travel=SW(a,52);
    if((int)x>(int)(width+4+travel)||(int)x<=3)return;
    unsigned value=native_runtime_map_divide((x-(half(width)+4))*SW(a,48),travel)+SW(a,44);
    unsigned minimum=SW(a,44);
    if((int)value>(int)SW(a,40)||(int)value<(int)minimum||value==SW(a,28))return;
    unsigned oldleft=SW(a,88);position_thumb(a,value);
    notify(window,a,10);
    if(oldleft!=SW(a,88))invalidate(window);
}

FN(native_settings_SliderUp)
void native_settings_SliderUp(unsigned window,unsigned x,unsigned y)
{
    (void)x;(void)y;
    unsigned a=native_gui_GetWindowAdditionalData(window);
    if(SW(a,8)){
        SW(a,8)=0;native_gui_ReleaseCapture();
        if(SW(a,104)==1)notify(window,a,9);
        invalidate(window);
    }
}

FN(native_settings_SliderProc)
int native_settings_SliderProc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    switch(message){
    case 0x31:invalidate(window);break;
    case 0x10:{
        unsigned a=native_gui_GetWindowAdditionalData(window);
        if(SW(a,104))native_settings_SliderKey(window,wp);
        break;
    }
    case 1:native_settings_SliderDown(window,(unsigned short)lp,lp>>16);break;
    case 4:{
        unsigned a=native_gui_GetWindowAdditionalData(window);
        if(SW(a,104))native_settings_SliderMove(window,(unsigned short)lp,lp>>16);
        break;
    }
    case 2:native_settings_SliderUp(window,(unsigned short)lp,lp>>16);break;
    case 0xb0:return 0;
    case 0xb1:{
        volatile DC *dc=native_gui_BeginPaint(window);
        native_settings_SliderPaint(window,(unsigned)dc);native_gui_EndPaint(window,dc);
        break;
    }
    }
    return (unsigned)native_gui_DefaultControlProc(window,message,wp,lp);
}

FN(native_settings_RegisterSlider)
unsigned native_settings_RegisterSlider(void)
{
    BasicClassInfo info;
    info.name=0x2210a24;info.mask=0;info.style=0;
    info.background=native_gui_GetSysPixelIndex(8);
    info.callback=native_settings_SliderProc;info.additional_data=0;
    return native_gui_RegisterWindowClass((unsigned)&info);
}
FN(native_settings_UnregisterSlider)
void native_settings_UnregisterSlider(void)
{native_gui_UnregisterWindowClass(0x2210a24);}
