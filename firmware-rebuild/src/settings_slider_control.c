/* SPDX-License-Identifier: Apache-2.0
 * SLIDERCTRL registration, painting and keyboard/capture notification flow. */
#include "native_settings_resources.h"
#include "settings_slider_abi.h"
#include "basic_controls_abi.h"
#include "native_gui_window_lifecycle_api.h"
#include "native_gui_hook_calls.h"
#include "native_gui_image_area.h"
#include "native_gui_fillbox.h"
#include "native_gui_frames.h"
static unsigned half(unsigned a){return (unsigned)((int)(a+(a>>31))>>1);}
static void invalidate(unsigned w){native_gui_InvalidateRect(w,0,1);}
static void notify(unsigned window,unsigned a,unsigned code)
{
    unsigned parent=native_gui_GetParent(window);
    native_gui_SendMessage(parent,0x42,(SW(a,m_nPos)<<16)|code,SW(a,m_nID));
}
static void position_thumb(unsigned a,unsigned value)
{
    unsigned width=SW(a,m_rtThumb.right)-SW(a,m_rtThumb.left);
    unsigned position=native_runtime_map_divide((value-SW(a,m_nRangeMin))*SW(a,m_nChannelWidth),SW(a,m_nRangeDelta));
    SW(a,m_nPos)=value;SW(a,m_rtThumb.left)=position+4;SW(a,m_rtThumb.right)=position+width+4;
}

FN(native_settings_SliderPaint)
void native_settings_SliderPaint(unsigned window,unsigned dc)
{
    unsigned a=native_gui_GetWindowAdditionalData(window);
    if(SW(a,m_pBgPic)){
        unsigned left=SW(a,m_rtChannel.left),right=SW(a,m_rtChannel.right),bottom=SW(a,m_rtChannel.bottom),top=SW(a,m_rtChannel.top);
        native_gui_PutImageArea((int)dc,(int)SW(a,m_rtChannel.left),(int)SW(a,m_rtChannel.top),
            (int)(right-left),(int)(bottom-top),(unsigned char*)SW(a,m_pBgPic));
    }else{
        unsigned r[4];native_gui_GetClientRect(window,r);
        native_gui_SetBrushColor(dc,native_gui_GetSysPixelIndex(8));
        native_gui_FillBox((int)(dc),(int)((int)r[0]),(int)((int)r[1]),(int)((int)r[2]),(int)((int)r[3]));
        native_gui_Draw3DDownFrame(dc,(int)SW(a,m_rtChannel.left),(int)SW(a,m_rtChannel.top),
            (int)SW(a,m_rtChannel.right),(int)SW(a,m_rtChannel.bottom),-1);
    }
    unsigned bitmap=SW(a,m_nThumbState)?SW(a,m_pThumbPicDown):SW(a,m_pThumbPicNormal);
    if(!bitmap)bitmap=SW(a,m_nThumbState)?BBK_SLIDER_IMAGE(pressed):BBK_SLIDER_IMAGE(normal);
    unsigned left=SW(a,m_rtThumb.left),right=SW(a,m_rtThumb.right),bottom=SW(a,m_rtThumb.bottom),top=SW(a,m_rtThumb.top);
    native_gui_PutImageArea((int)dc,(int)SW(a,m_rtThumb.left),(int)SW(a,m_rtThumb.top),
        (int)(right-left),(int)(bottom-top),(unsigned char*)bitmap);
}

FN(native_settings_SliderKey)
void native_settings_SliderKey(unsigned window,unsigned key)
{
    unsigned a=native_gui_GetWindowAdditionalData(window),changed=0,code=0;
    if(key==0x6a){
        unsigned old=SW(a,m_nPos),value=old+SW(a,m_nLineSize);SW(a,m_nPos)=value;
        unsigned maximum=SW(a,m_nRangeMax);if((int)value>(int)maximum)SW(a,m_nPos)=maximum;
        changed=SW(a,m_nPos)!=old;code=4;
    }else if(key==0x69){
        unsigned old=SW(a,m_nPos),value=old-SW(a,m_nLineSize);SW(a,m_nPos)=value;
        unsigned minimum=SW(a,m_nRangeMin);if((int)value<(int)minimum)SW(a,m_nPos)=minimum;
        changed=SW(a,m_nPos)!=old;code=3;
    }
    if(!changed)return;
    unsigned oldleft=SW(a,m_rtThumb.left),width=SW(a,m_rtThumb.right)-oldleft;
    unsigned position=native_runtime_map_divide((SW(a,m_nPos)-SW(a,m_nRangeMin))*SW(a,m_nChannelWidth),SW(a,m_nRangeDelta));
    SW(a,m_rtThumb.left)=position+4;SW(a,m_rtThumb.right)=position+width+4;
    notify(window,a,code);
    if(oldleft!=SW(a,m_rtThumb.left))invalidate(window);
}

FN(native_settings_SliderDown)
void native_settings_SliderDown(unsigned window,unsigned x,unsigned y)
{
    unsigned a=native_gui_GetWindowAdditionalData(window);
    if(native_gui_PtInRect((const volatile Rect *)&SW(a,m_rtThumb.left),(int)x,(int)y)){
        native_gui_SetCapture(window);SW(a,m_nThumbState)=1;invalidate(window);return;
    }
    if(!SW(a,m_bEnable))return;
    unsigned width=SW(a,m_rtThumb.right)-SW(a,m_rtThumb.left),travel=SW(a,m_nChannelWidth);
    if((int)x>(int)(width+4+travel)||(int)x<=3)return;
    unsigned value=native_runtime_map_divide((x-(half(width)+4))*SW(a,m_nRangeDelta),travel)+SW(a,m_nRangeMin);
    unsigned maximum=SW(a,m_nRangeMax);if((int)value>(int)maximum)value=maximum;
    unsigned minimum=SW(a,m_nRangeMin);if((int)value<(int)minimum)value=minimum;
    if(value==SW(a,m_nPos))return;
    unsigned oldleft=SW(a,m_rtThumb.left);position_thumb(a,value);
    notify(window,a,11);
    if(oldleft!=SW(a,m_rtThumb.left))invalidate(window);
}

FN(native_settings_SliderMove)
void native_settings_SliderMove(unsigned window,unsigned x,unsigned y)
{
    unsigned a=native_gui_GetWindowAdditionalData(window);
    if(!SW(a,m_nThumbState))return;
    int cx=(int)x,cy=(int)y;native_gui_ScreenToClient(window,&cx,&cy);x=(unsigned)cx;
    unsigned width=SW(a,m_rtThumb.right)-SW(a,m_rtThumb.left),travel=SW(a,m_nChannelWidth);
    if((int)x>(int)(width+4+travel)||(int)x<=3)return;
    unsigned value=native_runtime_map_divide((x-(half(width)+4))*SW(a,m_nRangeDelta),travel)+SW(a,m_nRangeMin);
    unsigned minimum=SW(a,m_nRangeMin);
    if((int)value>(int)SW(a,m_nRangeMax)||(int)value<(int)minimum||value==SW(a,m_nPos))return;
    unsigned oldleft=SW(a,m_rtThumb.left);position_thumb(a,value);
    notify(window,a,10);
    if(oldleft!=SW(a,m_rtThumb.left))invalidate(window);
}

FN(native_settings_SliderUp)
void native_settings_SliderUp(unsigned window,unsigned x,unsigned y)
{
    (void)x;(void)y;
    unsigned a=native_gui_GetWindowAdditionalData(window);
    if(SW(a,m_nThumbState)){
        SW(a,m_nThumbState)=0;native_gui_ReleaseCapture();
        if(SW(a,m_bEnable)==1)notify(window,a,9);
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
        if(SW(a,m_bEnable))native_settings_SliderKey(window,wp);
        break;
    }
    case 1:native_settings_SliderDown(window,(unsigned short)lp,lp>>16);break;
    case 4:{
        unsigned a=native_gui_GetWindowAdditionalData(window);
        if(SW(a,m_bEnable))native_settings_SliderMove(window,(unsigned short)lp,lp>>16);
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
    info.name=BBK_SLIDER_NAME;info.mask=0;info.style=0;
    info.background=native_gui_GetSysPixelIndex(8);
    info.callback=native_settings_SliderProc;info.additional_data=0;
    return native_gui_RegisterWindowClass((struct T_GUI_WndClass *)&info);
}
FN(native_settings_UnregisterSlider)
void native_settings_UnregisterSlider(void)
{native_gui_UnregisterWindowClass((const signed char *)BBK_SLIDER_NAME);}
