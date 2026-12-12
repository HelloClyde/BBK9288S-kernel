/* SPDX-License-Identifier: Apache-2.0
 * Slider lifetime and typed SDK method implementation. Arithmetic retains the
 * original low-word multiplication, signed comparisons and native division. */
#include "settings_slider_abi.h"
static void redraw(unsigned a){native_gui_InvalidateRect(SW(a,0),0,1);}
static unsigned half(unsigned a){return (unsigned)((int)(a+(a>>31))>>1);}
FN(native_settings_SliderEnable) void native_settings_SliderEnable(SettingsSlider *self){SW((unsigned)self,104)=1;}
FN(native_settings_SliderDisable) void native_settings_SliderDisable(SettingsSlider *self){SW((unsigned)self,104)=0;}
FN(native_settings_SliderDispose) void native_settings_SliderDispose(SettingsSlider *self)
{unsigned a=(unsigned)self;native_gui_ReleaseCapture();native_gui_DestroyControl(SW(a,0));native_runtime_free(a);}
#define GET_INT(n,off) FN(n) int n(SettingsSlider *self){return (int)SW((unsigned)self,off);}
#define SET_OLD(n,off) FN(n) int n(SettingsSlider *self,int value){unsigned a=(unsigned)self;int old=(int)SW(a,off);SW(a,off)=(unsigned)value;return old;}
GET_INT(native_settings_SliderGetLineSize,32)
SET_OLD(native_settings_SliderSetLineSize,32)
GET_INT(native_settings_SliderGetPageSize,36)
SET_OLD(native_settings_SliderSetPageSize,36)
GET_INT(native_settings_SliderGetRangeMax,40)
GET_INT(native_settings_SliderGetRangeMin,44)
GET_INT(native_settings_SliderGetPos,28)
FN(native_settings_SliderGetNumTics) unsigned native_settings_SliderGetNumTics(SettingsSlider *self){return SW((unsigned)self,64);}
FN(native_settings_SliderGetTicArray) unsigned *native_settings_SliderGetTicArray(SettingsSlider *self){return (unsigned *)SW((unsigned)self,68);}
FN(native_settings_SliderGetRange) void native_settings_SliderGetRange(SettingsSlider *self,int *minimum,int *maximum)
{unsigned a=(unsigned)self;*minimum=(int)SW(a,44);*maximum=(int)SW(a,40);}
static void move_thumb(unsigned a,unsigned delta,unsigned denominator)
{unsigned width=SW(a,96)-SW(a,88);unsigned left=native_runtime_map_divide((SW(a,52)-width)*delta,denominator);SW(a,88)=left+4;SW(a,96)=left+width+4;}
FN(native_settings_SliderSetRangeMin) void native_settings_SliderSetRangeMin(SettingsSlider *self,int value,unsigned paint)
{unsigned a=(unsigned)self,minimum=(unsigned)value;SW(a,44)=minimum;unsigned range=SW(a,40)-minimum;SW(a,48)=range;if(paint){move_thumb(a,SW(a,28)-minimum,range);redraw(a);}}
FN(native_settings_SliderSetRangeMax) void native_settings_SliderSetRangeMax(SettingsSlider *self,int value,unsigned paint)
{unsigned a=(unsigned)self,maximum=(unsigned)value;SW(a,40)=maximum;unsigned minimum=SW(a,44),range=maximum-minimum;SW(a,48)=range;if(range&&paint){move_thumb(a,SW(a,28)-minimum,range);redraw(a);}}
FN(native_settings_SliderSetRange) void native_settings_SliderSetRange(SettingsSlider *self,int min,int max,unsigned paint)
{unsigned a=(unsigned)self,minimum=(unsigned)min,maximum=(unsigned)max;SW(a,44)=minimum;SW(a,40)=maximum;unsigned range=maximum-minimum;SW(a,48)=range;if(paint){move_thumb(a,SW(a,28)-minimum,range);redraw(a);}}
FN(native_settings_SliderGetSelection) void native_settings_SliderGetSelection(SettingsSlider *self,int *start,int *end)
{unsigned a=(unsigned)self;*start=(int)SW(a,56);*end=(int)SW(a,60);}
FN(native_settings_SliderSetSelection) void native_settings_SliderSetSelection(SettingsSlider *self,int start,int end)
{unsigned a=(unsigned)self;SW(a,56)=(unsigned)start;SW(a,60)=(unsigned)end;}
FN(native_settings_SliderGetChannelRect) void native_settings_SliderGetChannelRect(SettingsSlider *self,SettingsRectangle *r)
{unsigned a=(unsigned)self;r->left=(int)SW(a,72);r->right=(int)SW(a,80);r->top=(int)SW(a,76);r->bottom=(int)SW(a,84);}
FN(native_settings_SliderGetThumbRect) void native_settings_SliderGetThumbRect(SettingsSlider *self,SettingsRectangle *r)
{unsigned a=(unsigned)self;r->left=(int)SW(a,88);r->right=(int)SW(a,96);r->top=(int)SW(a,92);r->bottom=(int)SW(a,100);}
FN(native_settings_SliderSetPos) void native_settings_SliderSetPos(SettingsSlider *self,int input)
{unsigned a=(unsigned)self,value=(unsigned)input;if((int)value>(int)SW(a,40))return;unsigned minimum=SW(a,44);if((int)value<(int)minimum)return;SW(a,28)=value;unsigned old=SW(a,88),width=SW(a,96)-old;unsigned position=native_runtime_map_divide((value-minimum)*SW(a,52),SW(a,48));SW(a,88)=position+4;SW(a,96)=position+width+4;if(old!=position+4)redraw(a);}
FN(native_settings_SliderGetTic) int native_settings_SliderGetTic(SettingsSlider *self,int index){(void)self;(void)index;return 0;}
FN(native_settings_SliderGetTicPos) int native_settings_SliderGetTicPos(SettingsSlider *self,int index){(void)self;(void)index;return 0;}
FN(native_settings_SliderSetTic) unsigned native_settings_SliderSetTic(SettingsSlider *self,int index){(void)self;(void)index;return 0;}
FN(native_settings_SliderSetTicFreq) void native_settings_SliderSetTicFreq(SettingsSlider *self,int frequency){(void)self;(void)frequency;}
FN(native_settings_SliderGetBuddy) int native_settings_SliderGetBuddy(SettingsSlider *self,unsigned location){(void)self;(void)location;return 0;}
FN(native_settings_SliderSetBuddy) int native_settings_SliderSetBuddy(SettingsSlider *self,int buddy,unsigned location){(void)self;(void)buddy;(void)location;return 0;}
FN(native_settings_SliderClearSelection) void native_settings_SliderClearSelection(SettingsSlider *self,unsigned paint)
{unsigned a=(unsigned)self;SW(a,56)=0;SW(a,60)=0;if(paint)redraw(a);}
FN(native_settings_SliderVerifyPos) void native_settings_SliderVerifyPos(SettingsSlider *self){SW((unsigned)self,28)=0;}
FN(native_settings_SliderClearTics) void native_settings_SliderClearTics(SettingsSlider *self,unsigned paint)
{unsigned a=(unsigned)self;SW(a,64)=0;SW(a,68)=0;if(paint)redraw(a);}

FN(native_settings_CreateSlider)
SettingsSlider *native_settings_CreateSlider(unsigned style,const SettingsRectangle *rectangle_input,const unsigned char *background,
    const SettingsRectangle *thumb_input,const unsigned char *normal,const unsigned char *down,int parent,unsigned id)
{
    unsigned rectangle=(unsigned)rectangle_input,background_pointer=(unsigned)background;
    unsigned thumb=(unsigned)thumb_input,bitmap=(unsigned)normal,pressed_bitmap=(unsigned)down;
    unsigned a=native_runtime_malloc(228);
    unsigned width=U32(rectangle+8)-U32(rectangle);
    unsigned bottom=U32(rectangle+12),height=bottom-U32(rectangle+4);
    if(!a)return 0;
    unsigned control_style=(style&0x00400000)?0x08400000:0x08000000;
    SW(a,12)=background_pointer;SW(a,16)=bitmap;SW(a,20)=pressed_bitmap;
    unsigned window=native_gui_CreateWindowEx(0x2210a24,0,control_style,0,id,
        (int)U32(rectangle),(int)U32(rectangle+4),(int)width,(int)height,parent,a);
    SW(a,24)=id;SW(a,0)=window;SW(a,4)=style;
    SW(a,28)=0;SW(a,32)=1;SW(a,36)=20;SW(a,40)=100;SW(a,44)=0;
    SW(a,56)=0;SW(a,60)=0;SW(a,64)=0;SW(a,68)=0;SW(a,48)=100;
    SW(a,8)=0;SW(a,104)=1;
    if(background_pointer){
        SW(a,72)=0;SW(a,80)=width;SW(a,76)=0;SW(a,84)=height;
    }else{
        SW(a,72)=4;SW(a,80)=width-4;
        unsigned mid=half(height);SW(a,76)=mid-2;SW(a,84)=mid+2;
    }
    if(!thumb){
        SW(a,88)=4;SW(a,96)=11;
        if(background_pointer){unsigned mid=half(height);SW(a,92)=mid-6;SW(a,100)=mid+6;}
        else{unsigned track_top=SW(a,76);SW(a,92)=track_top-3;SW(a,100)=track_top+9;}
    }else if(background_pointer){
        SW(a,88)=U32(thumb);SW(a,92)=U32(thumb+4);
        SW(a,96)=U32(thumb+8);SW(a,100)=U32(thumb+12);
    }else{
        SW(a,88)=4;unsigned b=U32(thumb+12),t=U32(thumb+4);
        SW(a,92)=half(height-(b-t));
        SW(a,96)=U32(thumb+8)-(U32(thumb)-4);
        SW(a,100)=SW(a,76)+b-t;
    }
    SW(a,52)=width-(SW(a,96)-SW(a,88)+8);
    SL(a)->Destroy=native_settings_SliderDispose;
    SL(a)->GetLineSize=native_settings_SliderGetLineSize;SL(a)->SetLineSize=native_settings_SliderSetLineSize;
    SL(a)->GetPageSize=native_settings_SliderGetPageSize;SL(a)->SetPageSize=native_settings_SliderSetPageSize;
    SL(a)->GetRangeMax=native_settings_SliderGetRangeMax;SL(a)->GetRangeMin=native_settings_SliderGetRangeMin;
    SL(a)->GetRange=native_settings_SliderGetRange;SL(a)->SetRangeMin=native_settings_SliderSetRangeMin;
    SL(a)->SetRangeMax=native_settings_SliderSetRangeMax;SL(a)->SetRange=native_settings_SliderSetRange;
    SL(a)->GetSelection=native_settings_SliderGetSelection;SL(a)->SetSelection=native_settings_SliderSetSelection;
    SL(a)->GetChannelRect=native_settings_SliderGetChannelRect;SL(a)->GetThumbRect=native_settings_SliderGetThumbRect;
    SL(a)->GetPos=native_settings_SliderGetPos;SL(a)->SetPos=native_settings_SliderSetPos;
    SL(a)->GetNumTics=native_settings_SliderGetNumTics;SL(a)->GetTicArray=native_settings_SliderGetTicArray;
    SL(a)->GetTic=native_settings_SliderGetTic;SL(a)->GetTicPos=native_settings_SliderGetTicPos;
    SL(a)->SetTic=native_settings_SliderSetTic;SL(a)->SetTicFreq=native_settings_SliderSetTicFreq;
    SL(a)->GetBuddy=native_settings_SliderGetBuddy;SL(a)->SetBuddy=native_settings_SliderSetBuddy;
    SL(a)->ClearSel=native_settings_SliderClearSelection;SL(a)->VerifyPos=native_settings_SliderVerifyPos;
    SL(a)->ClearTics=native_settings_SliderClearTics;
    SL(a)->Enable=native_settings_SliderEnable;SL(a)->Disable=native_settings_SliderDisable;
    return SP(a);
}

