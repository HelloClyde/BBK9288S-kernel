/* SPDX-License-Identifier: Apache-2.0
 * Slider lifetime and typed SDK method implementation. Arithmetic retains the
 * original low-word multiplication, signed comparisons and native division. */
#include "native_settings_resources.h"
#include "settings_slider_abi.h"
#include "native_gui_window_style.h"
static void redraw(unsigned a){native_gui_InvalidateRect(SW(a,m_hwnd),0,1);}
static unsigned half(unsigned a){return (unsigned)((int)(a+(a>>31))>>1);}
FN(native_settings_SliderEnable) void native_settings_SliderEnable(SettingsSlider *self){SW((unsigned)self,m_bEnable)=1;}
FN(native_settings_SliderDisable) void native_settings_SliderDisable(SettingsSlider *self){SW((unsigned)self,m_bEnable)=0;}
FN(native_settings_SliderDispose) void native_settings_SliderDispose(SettingsSlider *self)
{unsigned a=(unsigned)self;native_gui_ReleaseCapture();native_gui_DestroyControl(SW(a,m_hwnd));native_runtime_free(a);}
#define GET_INT(n,member) FN(n) int n(SettingsSlider *self){return (int)SW((unsigned)self,member);}
#define SET_OLD(n,member) FN(n) int n(SettingsSlider *self,int value){unsigned a=(unsigned)self;int old=(int)SW(a,member);SW(a,member)=(unsigned)value;return old;}
GET_INT(native_settings_SliderGetLineSize,m_nLineSize)
SET_OLD(native_settings_SliderSetLineSize,m_nLineSize)
GET_INT(native_settings_SliderGetPageSize,m_nPageSize)
SET_OLD(native_settings_SliderSetPageSize,m_nPageSize)
GET_INT(native_settings_SliderGetRangeMax,m_nRangeMax)
GET_INT(native_settings_SliderGetRangeMin,m_nRangeMin)
GET_INT(native_settings_SliderGetPos,m_nPos)
FN(native_settings_SliderGetNumTics) unsigned native_settings_SliderGetNumTics(SettingsSlider *self){return SW((unsigned)self,m_dwNumTics);}
FN(native_settings_SliderGetTicArray) unsigned *native_settings_SliderGetTicArray(SettingsSlider *self){return (unsigned *)SW((unsigned)self,m_pTicArray);}
FN(native_settings_SliderGetRange) void native_settings_SliderGetRange(SettingsSlider *self,int *minimum,int *maximum)
{unsigned a=(unsigned)self;*minimum=(int)SW(a,m_nRangeMin);*maximum=(int)SW(a,m_nRangeMax);}
static void move_thumb(unsigned a,unsigned delta,unsigned denominator)
{unsigned width=SW(a,m_rtThumb.right)-SW(a,m_rtThumb.left);unsigned left=native_runtime_map_divide((SW(a,m_nChannelWidth)-width)*delta,denominator);SW(a,m_rtThumb.left)=left+4;SW(a,m_rtThumb.right)=left+width+4;}
FN(native_settings_SliderSetRangeMin) void native_settings_SliderSetRangeMin(SettingsSlider *self,int value,unsigned paint)
{unsigned a=(unsigned)self,minimum=(unsigned)value;SW(a,m_nRangeMin)=minimum;unsigned range=SW(a,m_nRangeMax)-minimum;SW(a,m_nRangeDelta)=range;if(paint){move_thumb(a,SW(a,m_nPos)-minimum,range);redraw(a);}}
FN(native_settings_SliderSetRangeMax) void native_settings_SliderSetRangeMax(SettingsSlider *self,int value,unsigned paint)
{unsigned a=(unsigned)self,maximum=(unsigned)value;SW(a,m_nRangeMax)=maximum;unsigned minimum=SW(a,m_nRangeMin),range=maximum-minimum;SW(a,m_nRangeDelta)=range;if(range&&paint){move_thumb(a,SW(a,m_nPos)-minimum,range);redraw(a);}}
FN(native_settings_SliderSetRange) void native_settings_SliderSetRange(SettingsSlider *self,int min,int max,unsigned paint)
{unsigned a=(unsigned)self,minimum=(unsigned)min,maximum=(unsigned)max;SW(a,m_nRangeMin)=minimum;SW(a,m_nRangeMax)=maximum;unsigned range=maximum-minimum;SW(a,m_nRangeDelta)=range;if(paint){move_thumb(a,SW(a,m_nPos)-minimum,range);redraw(a);}}
FN(native_settings_SliderGetSelection) void native_settings_SliderGetSelection(SettingsSlider *self,int *start,int *end)
{unsigned a=(unsigned)self;*start=(int)SW(a,m_nSelStart);*end=(int)SW(a,m_nSelEnd);}
FN(native_settings_SliderSetSelection) void native_settings_SliderSetSelection(SettingsSlider *self,int start,int end)
{unsigned a=(unsigned)self;SW(a,m_nSelStart)=(unsigned)start;SW(a,m_nSelEnd)=(unsigned)end;}
FN(native_settings_SliderGetChannelRect) void native_settings_SliderGetChannelRect(SettingsSlider *self,SettingsRectangle *r)
{unsigned a=(unsigned)self;r->left=(int)SW(a,m_rtChannel.left);r->right=(int)SW(a,m_rtChannel.right);r->top=(int)SW(a,m_rtChannel.top);r->bottom=(int)SW(a,m_rtChannel.bottom);}
FN(native_settings_SliderGetThumbRect) void native_settings_SliderGetThumbRect(SettingsSlider *self,SettingsRectangle *r)
{unsigned a=(unsigned)self;r->left=(int)SW(a,m_rtThumb.left);r->right=(int)SW(a,m_rtThumb.right);r->top=(int)SW(a,m_rtThumb.top);r->bottom=(int)SW(a,m_rtThumb.bottom);}
FN(native_settings_SliderSetPos) void native_settings_SliderSetPos(SettingsSlider *self,int input)
{unsigned a=(unsigned)self,value=(unsigned)input;if((int)value>(int)SW(a,m_nRangeMax))return;unsigned minimum=SW(a,m_nRangeMin);if((int)value<(int)minimum)return;SW(a,m_nPos)=value;unsigned old=SW(a,m_rtThumb.left),width=SW(a,m_rtThumb.right)-old;unsigned position=native_runtime_map_divide((value-minimum)*SW(a,m_nChannelWidth),SW(a,m_nRangeDelta));SW(a,m_rtThumb.left)=position+4;SW(a,m_rtThumb.right)=position+width+4;if(old!=position+4)redraw(a);}
FN(native_settings_SliderGetTic) int native_settings_SliderGetTic(SettingsSlider *self,int index){(void)self;(void)index;return 0;}
FN(native_settings_SliderGetTicPos) int native_settings_SliderGetTicPos(SettingsSlider *self,int index){(void)self;(void)index;return 0;}
FN(native_settings_SliderSetTic) unsigned native_settings_SliderSetTic(SettingsSlider *self,int index){(void)self;(void)index;return 0;}
FN(native_settings_SliderSetTicFreq) void native_settings_SliderSetTicFreq(SettingsSlider *self,int frequency){(void)self;(void)frequency;}
FN(native_settings_SliderGetBuddy) int native_settings_SliderGetBuddy(SettingsSlider *self,unsigned location){(void)self;(void)location;return 0;}
FN(native_settings_SliderSetBuddy) int native_settings_SliderSetBuddy(SettingsSlider *self,int buddy,unsigned location){(void)self;(void)buddy;(void)location;return 0;}
FN(native_settings_SliderClearSelection) void native_settings_SliderClearSelection(SettingsSlider *self,unsigned paint)
{unsigned a=(unsigned)self;SW(a,m_nSelStart)=0;SW(a,m_nSelEnd)=0;if(paint)redraw(a);}
FN(native_settings_SliderVerifyPos) void native_settings_SliderVerifyPos(SettingsSlider *self){SW((unsigned)self,m_nPos)=0;}
FN(native_settings_SliderClearTics) void native_settings_SliderClearTics(SettingsSlider *self,unsigned paint)
{unsigned a=(unsigned)self;SW(a,m_dwNumTics)=0;SW(a,m_pTicArray)=0;if(paint)redraw(a);}

FN(native_settings_CreateSlider)
SettingsSlider *native_settings_CreateSlider(unsigned style,const SettingsRectangle *rectangle_input,const unsigned char *background,
    const SettingsRectangle *thumb_input,const unsigned char *normal,const unsigned char *down,int parent,unsigned id)
{
    /* Read SDK coordinates as signed words, then use unsigned C33
     * subtraction throughout. The second left/top reads are intentional. */
    const volatile SettingsRectangle *rectangle=rectangle_input,*thumb=thumb_input;
    unsigned background_pointer=(unsigned)background;
    unsigned bitmap=(unsigned)normal,pressed_bitmap=(unsigned)down;
    unsigned a=native_runtime_malloc(sizeof(SettingsSlider));
    unsigned width=(unsigned)rectangle->right-(unsigned)rectangle->left;
    unsigned bottom=(unsigned)rectangle->bottom,height=bottom-(unsigned)rectangle->top;
    if(!a)return 0;
    unsigned control_style=(style&BBK_WS_BORDER)?(BBK_WS_VISIBLE|BBK_WS_BORDER):BBK_WS_VISIBLE;
    SW(a,m_pBgPic)=background_pointer;SW(a,m_pThumbPicNormal)=bitmap;SW(a,m_pThumbPicDown)=pressed_bitmap;
    unsigned window=native_gui_CreateWindowEx(BBK_SLIDER_NAME,0,control_style,0,id,
        rectangle->left,rectangle->top,(int)width,(int)height,parent,a);
    SW(a,m_nID)=id;SW(a,m_hwnd)=window;SW(a,m_dwStyle)=style;
    SW(a,m_nPos)=0;SW(a,m_nLineSize)=1;SW(a,m_nPageSize)=20;SW(a,m_nRangeMax)=100;SW(a,m_nRangeMin)=0;
    SW(a,m_nSelStart)=0;SW(a,m_nSelEnd)=0;SW(a,m_dwNumTics)=0;SW(a,m_pTicArray)=0;SW(a,m_nRangeDelta)=100;
    SW(a,m_nThumbState)=0;SW(a,m_bEnable)=1;
    if(background_pointer){
        SW(a,m_rtChannel.left)=0;SW(a,m_rtChannel.right)=width;SW(a,m_rtChannel.top)=0;SW(a,m_rtChannel.bottom)=height;
    }else{
        SW(a,m_rtChannel.left)=4;SW(a,m_rtChannel.right)=width-4;
        unsigned mid=half(height);SW(a,m_rtChannel.top)=mid-2;SW(a,m_rtChannel.bottom)=mid+2;
    }
    if(!thumb){
        SW(a,m_rtThumb.left)=4;SW(a,m_rtThumb.right)=11;
        if(background_pointer){unsigned mid=half(height);SW(a,m_rtThumb.top)=mid-6;SW(a,m_rtThumb.bottom)=mid+6;}
        else{unsigned track_top=SW(a,m_rtChannel.top);SW(a,m_rtThumb.top)=track_top-3;SW(a,m_rtThumb.bottom)=track_top+9;}
    }else if(background_pointer){
        SW(a,m_rtThumb.left)=(unsigned)thumb->left;SW(a,m_rtThumb.top)=(unsigned)thumb->top;
        SW(a,m_rtThumb.right)=(unsigned)thumb->right;SW(a,m_rtThumb.bottom)=(unsigned)thumb->bottom;
    }else{
        SW(a,m_rtThumb.left)=4;unsigned b=(unsigned)thumb->bottom,t=(unsigned)thumb->top;
        SW(a,m_rtThumb.top)=half(height-(b-t));
        SW(a,m_rtThumb.right)=(unsigned)thumb->right-((unsigned)thumb->left-4);
        /* Factory uses the track top here, even when the thumb is taller. */
        SW(a,m_rtThumb.bottom)=SW(a,m_rtChannel.top)+b-t;
    }
    SW(a,m_nChannelWidth)=width-(SW(a,m_rtThumb.right)-SW(a,m_rtThumb.left)+8);
    /* Install every SDK slot with one volatile word store in factory order.
     * The same assertions apply to the standalone and SDK declarations. */
    volatile SettingsSlider *slider=SP(a);
#define INSTALL_SLIDER_METHOD(offset,member,method) \
    _Static_assert(offsetof(SettingsSlider,member)==(offset) && \
                   sizeof(slider->member)==4 && \
                   __builtin_types_compatible_p(__typeof__(slider->member), \
                                                __typeof__(&native_settings_Slider##method)), \
                   "SDK slider " #member " binding"); \
    slider->member=native_settings_Slider##method
    INSTALL_SLIDER_METHOD(108,Destroy,Dispose);
    INSTALL_SLIDER_METHOD(112,GetLineSize,GetLineSize);
    INSTALL_SLIDER_METHOD(116,SetLineSize,SetLineSize);
    INSTALL_SLIDER_METHOD(120,GetPageSize,GetPageSize);
    INSTALL_SLIDER_METHOD(124,SetPageSize,SetPageSize);
    INSTALL_SLIDER_METHOD(128,GetRangeMax,GetRangeMax);
    INSTALL_SLIDER_METHOD(132,GetRangeMin,GetRangeMin);
    INSTALL_SLIDER_METHOD(136,GetRange,GetRange);
    INSTALL_SLIDER_METHOD(140,SetRangeMin,SetRangeMin);
    INSTALL_SLIDER_METHOD(144,SetRangeMax,SetRangeMax);
    INSTALL_SLIDER_METHOD(148,SetRange,SetRange);
    INSTALL_SLIDER_METHOD(152,GetSelection,GetSelection);
    INSTALL_SLIDER_METHOD(156,SetSelection,SetSelection);
    INSTALL_SLIDER_METHOD(160,GetChannelRect,GetChannelRect);
    INSTALL_SLIDER_METHOD(164,GetThumbRect,GetThumbRect);
    INSTALL_SLIDER_METHOD(168,GetPos,GetPos);
    INSTALL_SLIDER_METHOD(172,SetPos,SetPos);
    INSTALL_SLIDER_METHOD(176,GetNumTics,GetNumTics);
    INSTALL_SLIDER_METHOD(180,GetTicArray,GetTicArray);
    INSTALL_SLIDER_METHOD(184,GetTic,GetTic);
    INSTALL_SLIDER_METHOD(188,GetTicPos,GetTicPos);
    INSTALL_SLIDER_METHOD(192,SetTic,SetTic);
    INSTALL_SLIDER_METHOD(196,SetTicFreq,SetTicFreq);
    INSTALL_SLIDER_METHOD(200,GetBuddy,GetBuddy);
    INSTALL_SLIDER_METHOD(204,SetBuddy,SetBuddy);
    INSTALL_SLIDER_METHOD(208,ClearSel,ClearSelection);
    INSTALL_SLIDER_METHOD(212,VerifyPos,VerifyPos);
    INSTALL_SLIDER_METHOD(216,ClearTics,ClearTics);
    INSTALL_SLIDER_METHOD(220,Enable,Enable);
    INSTALL_SLIDER_METHOD(224,Disable,Disable);
#undef INSTALL_SLIDER_METHOD
    return SP(a);
}

