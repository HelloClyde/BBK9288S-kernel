/* SPDX-License-Identifier: Apache-2.0
 * The original eleven-page options procedure. Input, live preview, cancel,
 * capture, painting and final persistence preserve their original order. */
#include "settings_slider_abi.h"
#include "settings_config_abi.h"
#include "settings_option_helpers.h"
#include "basic_controls_abi.h"

struct T_GUI_LogFont *settings_backend_CreateLogFont(const signed char*,const signed char*,const signed char*,signed char,signed char,signed char,signed char,signed char,signed char,int,int);
void settings_backend_DestroyLogFont(struct T_GUI_LogFont*);
struct T_GUI_LogFont *settings_backend_SetHdcFont(int,unsigned char);
int settings_backend_TextOutLen(int,int,int,const signed char*,int);
unsigned native_runtime_signed_divide(unsigned,unsigned);

#define CURRENT0 0x238f148u
#define CURRENT1 0x238f149u
#define OLD0 0x238f160u
#define OLD1 0x238f161u
#define SLIDER0 0x238f14cu
#define SLIDER1 0x238f150u
#define KEYDOWN 0x238f154u
#define MOUSEDOWN 0x238f158u
#define EDIT 0x238f15cu
#define OPTION_PTR 0x22f8590u
#define TEXT 0x22f8594u
#define FOCUS 0x22f85bcu
#define POINT 0x22f85c0u
#define BINARY_VALUE 0x22f85f0u
#define FONT 0x22f85f4u
#define RECT0 0x22f85fcu
#define RECT1 0x22f860cu
#define RECT2 0x22f861cu
#define THUMB 0x22f862cu

static unsigned option(void){return U32(U32(OPTION_PTR));}
static void close_window(unsigned window){native_gui_SendMessage(window,0x66,0,0);}
static void set_value(unsigned slot,unsigned value)
{unsigned a=U32(slot);SL(a)->SetPos(SP(a),value);}
static unsigned get_value(unsigned slot)
{unsigned a=U32(slot);return SL(a)->GetPos(SP(a));}
static void dispose(unsigned slot)
{unsigned a=U32(slot);if(a)SL(a)->Destroy(SP(a));}
static void configure(unsigned slot,unsigned minimum,unsigned maximum,unsigned step)
{
    unsigned a=U32(slot);SL(a)->SetRange(SP(a),minimum,maximum,1);
    set_value(slot,U8(CURRENT0));
    if(step){a=U32(slot);SL(a)->SetLineSize(SP(a),step);}
}
static unsigned create_slider(unsigned window,unsigned rect,unsigned id)
{return (unsigned)native_settings_CreateSlider(0,(const SettingsRectangle *)rect,0,(const SettingsRectangle *)THUMB,(const unsigned char *)0x2229860,(const unsigned char *)0x22298e8,(int)window,id);}
static void text_out(unsigned dc,unsigned rect)
{settings_backend_TextOutLen((int)(dc),(int)U32(rect),(int)(U32(rect+4)-20),(const signed char*)(TEXT),-1);}
static void format_label(unsigned index,unsigned second)
{
    unsigned value=U8(second?CURRENT1:CURRENT0),format;
    switch(index){
    case 0:format=value?0x22179b0:0x22179c8;break;
    case 1:format=0x2217a1c;break;
    case 3:format=value?0x2217a2c:0x2217a4c;break;
    case 4:format=second?0x2217aa8:0x2217a98;break;
    case 5:format=0x2217a68;break;
    case 6:format=0x2217a80;break;
    case 8:
        if(value==100){settings_backend_sprintf(TEXT,0x22179dc);return;}
        format=0x22179fc;value=(unsigned char)native_runtime_signed_divide(value,10);break;
    default:return;
    }
    settings_backend_sprintf(TEXT,format,value);
}
static void focus_markers(unsigned dc)
{
    unsigned focus=U32(FOCUS);if(focus==~0u)return;
    settings_backend_DrawBitmapPart(dc,90,(int)(U32(RECT1+4)-22),20,16,0x22273b8,focus?20:0,0);
    settings_backend_DrawBitmapPart(dc,90,(int)(U32(RECT2+4)-22),20,16,0x22273b8,U32(FOCUS)?0:20,0);
}
static void binary_point(void)
{
    native_settings_IndexPoint(POINT,U8(FOCUS),28,64,49,80,82,80,2);
}
static void draw_binary(unsigned dc,unsigned index)
{
    binary_point();unsigned x=U16(POINT),y=U16(POINT+2);
    settings_backend_DrawBitmapPart(dc,(int)x,(int)y,21,16,
        index==7?0x2225468:0x2211ed0,(int)x,(int)y);
}
static void background(unsigned dc)
{native_settings_DrawOptionBitmap(dc,0,0,0,0,(unsigned short)option());}
static unsigned point_index(unsigned x,unsigned y,unsigned volume,unsigned release)
{
    if(volume)return (unsigned)native_settings_PointIndex(x,y,U32(RECT1),U32(RECT1+4)-20,
        U32(RECT1+8),U32(RECT1+12),U32(RECT1+8),U32(RECT2+4)-20,1,2,release?1:1);
    return (unsigned)native_settings_PointIndex(x,y,28,64,49,80,82,80,2,1,1);
}
static void apply_current(unsigned index)
{
    switch(index){
    case 0:native_settings_SetBacklight(U8(CURRENT0),0);break;
    case 1:native_settings_SetBrightness(U8(CURRENT0),0);break;
    case 3:native_settings_SetBrowse(U8(CURRENT0),0);break;
    case 4:native_settings_SetPrimaryVolume(U8(CURRENT0),0);native_settings_SetSecondaryVolume(U8(CURRENT1),0);break;
    case 5:native_settings_SetAutoPower(U8(CURRENT0),0);break;
    case 6:native_settings_SetAutoBacklight(U8(CURRENT0),0);break;
    case 7:
        native_settings_SetKeyTone(U8(CURRENT0),0);
        /* Factory rollback falls directly into the language setter. */
        native_settings_SetLanguage(U8(CURRENT0),0);break;
    case 8:native_settings_SetHandwrite(U8(CURRENT0),0);break;
    case 9:native_settings_SetLanguage(U8(CURRENT0),0);break;
    }
}
static void finish_close(unsigned window)
{
    if(U8(OLD0)!=U8(CURRENT0)||U8(OLD1)!=U8(CURRENT1)){
        if(settings_backend_MessageBox(0,0x2217ab8,0x2217ad4,2)!=6){
            U8(CURRENT0)=U8(OLD0);U8(CURRENT1)=U8(OLD1);apply_current(option());
        }
    }
    unsigned index=option();
    if(index<=1||index==8||index==3||index==5||index==6)dispose(SLIDER0);
    else if(index==4){dispose(SLIDER0);dispose(SLIDER1);}
    if(U32(EDIT)){native_gui_DestroyControl(U32(EDIT));U32(EDIT)=0;}
    native_settings_WriteRecord(0x22f8554);
    settings_backend_DestroyLogFont((struct T_GUI_LogFont*)(U32(FONT)));
    native_gui_DestroyMainWindow(window);native_gui_PostQuitMessage(window);
}

static void create_page(unsigned window)
{
    U32(OPTION_PTR)=native_gui_GetWindowAdditionalData(window);
    native_settings_OptionInit(window,U16(U32(OPTION_PTR)));
    if(option()==10){
        char title[32];settings_backend_sprintf((unsigned)title,0x221797c,0x2217984,0x2217990);
        native_gui_SetWindowCaption(window,(unsigned)title);
    }else native_gui_SetWindowCaption(window,0x2215f80+option()*10);
    U32(FONT)=(unsigned)settings_backend_CreateLogFont((const signed char*)(0),(const signed char*)(0x2217998),(const signed char*)(0x22179a0),(signed char)(0x72),(signed char)(0x72),(signed char)(0x6e),(signed char)(0x63),(signed char)(0x6e),(signed char)(0x6e),12,0);
    volatile DC *dc=native_gui_GetClientDC(window);native_gui_SelectFont((int)((unsigned)dc),(struct T_GUI_LogFont*)(U32(FONT)));
    background((unsigned)dc);native_gui_ReleaseDC(dc);
    U32(RECT0)=10;U32(RECT0+8)=150;U32(RECT0+4)=150;U32(RECT0+12)=190;
    U32(RECT1)=10;U32(RECT1+8)=140;U32(RECT1+4)=40;U32(RECT1+12)=80;
    U32(RECT2)=10;U32(RECT2+8)=140;U32(RECT2+4)=140;U32(RECT2+12)=180;
    U32(THUMB)=0;U32(THUMB+8)=20;U32(THUMB+4)=0;U32(THUMB+12)=24;
    if(option()==10){
        U32(EDIT)=native_gui_CreateWindowEx(0x22179a4,0x22178c0,0x48080000,0,0x22b,0,0,160,200,window,0);
        U8(native_gui_GetWindowAdditionalData(U32(EDIT))+30)=0;
        native_gui_SendMessage(U32(EDIT),0x80a,16,0x2216d68);native_gui_SetFocus(U32(EDIT));
        U8(OLD0)=U8(CURRENT0);U8(OLD1)=U8(CURRENT1);return;
    }
    dc=native_gui_GetClientDC(window);native_gui_SetInstantPaint(1);
    unsigned index=option();
    switch(index){
    case 0:U8(CURRENT0)=native_settings_GetBacklight();U8(OLD0)=U8(CURRENT0);break;
    case 1:U8(CURRENT0)=native_settings_GetBrightness();U8(OLD0)=U8(CURRENT0);break;
    case 3:U8(CURRENT0)=native_settings_GetBrowse();U8(OLD0)=U8(CURRENT0);break;
    case 5:U8(CURRENT0)=native_settings_GetAutoPower();U8(OLD0)=U8(CURRENT0);break;
    case 6:U8(CURRENT0)=native_settings_GetAutoBacklight();U8(OLD0)=U8(CURRENT0);break;
    case 8:U8(CURRENT0)=native_settings_GetHandwrite();U8(OLD0)=U8(CURRENT0);break;
    case 4:
        U32(SLIDER0)=create_slider(window,RECT1,0);
        {unsigned a=U32(SLIDER0);SL(a)->SetRange(SP(a),0,U8(0x22109c8),1);}
        U8(CURRENT0)=native_settings_GetPrimaryVolume();U8(OLD0)=U8(CURRENT0);set_value(SLIDER0,U8(CURRENT0));
        U32(SLIDER1)=create_slider(window,RECT2,1);
        {unsigned a=U32(SLIDER1);SL(a)->SetRange(SP(a),0,U8(0x22109c9),1);}
        U8(CURRENT1)=native_settings_SecondaryVolumePercent();U8(OLD1)=U8(CURRENT1);set_value(SLIDER1,U8(CURRENT1));
        native_gui_SetFocus(SW(U32(SLIDER0),0));U32(FOCUS)=0;break;
    case 7:
        U32(BINARY_VALUE)=native_settings_GetKeyTone();U8(CURRENT0)=U8(BINARY_VALUE);U8(OLD0)=U8(CURRENT0);
        U32(FOCUS)=U32(BINARY_VALUE)?0:1;draw_binary((unsigned)dc,index);break;
    case 9:
        U32(BINARY_VALUE)=(unsigned char)native_settings_GetLanguage();U8(CURRENT0)=U8(BINARY_VALUE);U8(OLD0)=U8(CURRENT0);
        U32(FOCUS)=U32(BINARY_VALUE)?0:1;draw_binary((unsigned)dc,index);break;
    }
    if(index==0||index==1||index==3||index==5||index==6||index==8){
        U32(SLIDER0)=create_slider(window,RECT0,0);
        unsigned minimum=index==8?20:(index==5||index==6?1:0);
        unsigned limit=index==0?0x22109b8:index==1?0x22109ba:index==3?0x22109cc:index==5?0x22109cd:index==6?0x22109ce:0x22109cf;
        configure(SLIDER0,minimum,U8(limit),index==8?10:0);
        format_label(index,0);text_out((unsigned)dc,RECT0);native_gui_SetFocus(SW(U32(SLIDER0),0));
    }
    U8(OLD1)=U8(CURRENT1);native_gui_SetInstantPaint(0);native_gui_ReleaseDC(dc);
}

static void paint_page(unsigned window)
{
    volatile DC *dc=native_gui_BeginPaint(window);native_gui_SelectFont((int)((unsigned)dc),(struct T_GUI_LogFont*)(U32(FONT)));background((unsigned)dc);
    unsigned index=option();
    if(index==0||index==1||index==3||index==5||index==6||index==8){
        format_label(index,0);text_out((unsigned)dc,RECT0);set_value(SLIDER0,U8(CURRENT0));
    }else if(index==4){
        format_label(index,0);text_out((unsigned)dc,RECT1);set_value(SLIDER0,U8(CURRENT0));
        format_label(index,1);text_out((unsigned)dc,RECT2);set_value(SLIDER1,U8(CURRENT1));focus_markers((unsigned)dc);
    }else if(index==7||index==9){U32(FOCUS)=U32(BINARY_VALUE)?0:1;draw_binary((unsigned)dc,index);}
    native_gui_EndPaint(window,dc);
}

static void slider_changed(unsigned window)
{
    volatile DC *dc=native_gui_GetClientDC(window);unsigned temporary_font=(unsigned)settings_backend_SetHdcFont((int)((unsigned)dc),(unsigned char)(0));
    unsigned index=option();
    if(index==0||index==1||index==3||index==4||index==5||index==6||index==8){
        unsigned value=get_value(SLIDER0);
        if(index==8)value=native_runtime_map_divide(value,10)*10;
        U8(CURRENT0)=value;format_label(index,0);
        native_gui_SetInstantPaint(1);text_out((unsigned)dc,index==4?RECT1:RECT0);native_gui_SetInstantPaint(0);
        if(index==1){if(U8(CURRENT0)!=(unsigned char)native_settings_GetBrightness())native_settings_SetBrightness(U8(CURRENT0),0);}
        else if(index==4)native_settings_SetPrimaryVolume(U8(CURRENT0),0);
        else if(index==0)native_settings_SetBacklight(U8(CURRENT0),0);
        else if(index==3)native_settings_SetBrowse(U8(CURRENT0),0);
        else if(index==5)native_settings_SetAutoPower(U8(CURRENT0),0);
        else if(index==6)native_settings_SetAutoBacklight(U8(CURRENT0),0);
        else native_settings_SetHandwrite(U8(CURRENT0),0);
        if(index==4){
            U8(CURRENT1)=get_value(SLIDER1);format_label(index,1);
            native_gui_SetInstantPaint(1);text_out((unsigned)dc,RECT2);native_gui_SetInstantPaint(0);
            native_settings_SetSecondaryVolume(U8(CURRENT1),0);focus_markers((unsigned)dc);
        }
    }
    native_gui_ReleaseDC(dc);settings_backend_DestroyLogFont((struct T_GUI_LogFont*)(temporary_font));
}

FN(native_settings_OptionsProc)
int native_settings_OptionsProc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    unsigned key=(unsigned short)wp;
    switch(message){
    case 0x60:create_page(window);break;
    case 0xb1:paint_page(window);break;
    case 0x7fd:settings_backend_Help(window,U32(0x238f108+option()*4));break;
    case 0x42:slider_changed(window);break;
    case 0x30:
        if(option()==4){U8(CURRENT0)=native_settings_GetPrimaryVolume();U8(CURRENT1)=native_settings_SecondaryVolumePercent();}
        native_gui_InvalidateRect(window,0,1);break;
    case 1:{
        U32(MOUSEDOWN)=1;unsigned x=(unsigned short)lp,y=lp>>16;
        volatile DC *dc=native_gui_GetClientDC(window);native_gui_SetInstantPaint(1);
        if(option()==4){
            unsigned old=U32(FOCUS);U32(FOCUS)=point_index(x,y,1,0);
            if(U32(FOCUS)==~0u)U32(FOCUS)=old;
            else{
                native_gui_SetFocus(SW(U32(U32(FOCUS)?SLIDER1:SLIDER0),0));
                focus_markers((unsigned)dc);
            }
        }
        native_gui_ReleaseDC(dc);native_gui_SetInstantPaint(0);break;
    }
    case 2:{
        if(!U32(MOUSEDOWN))return 1;
        U32(MOUSEDOWN)=0;U32(0x22f85e4)=1;
        unsigned x=(unsigned short)lp,y=lp>>16,close=1;
        volatile DC *dc=native_gui_GetClientDC(window);native_gui_SelectFont((int)((unsigned)dc),(struct T_GUI_LogFont*)(U32(FONT)));native_gui_SetInstantPaint(1);
        unsigned index=option();
        if(index==4){
            unsigned old=U32(FOCUS);U32(FOCUS)=point_index(x,y,1,1);close=0;
            if(U32(FOCUS)==~0u)U32(FOCUS)=old;
        }else if(index==7||index==9){
            U32(FOCUS)=point_index(x,y,0,1);
            if(U32(FOCUS)==~0u){native_gui_ReleaseDC(dc);return 0;}
            binary_point();background((unsigned)dc);
            unsigned px=U16(POINT),py=U16(POINT+2);
            settings_backend_DrawBitmapPart((unsigned)dc,(int)px,(int)py,21,16,index==7?0x2225468:0x2211ed0,(int)px,(int)py);
            U32(BINARY_VALUE)=(U32(FOCUS)&1)?0:1;U8(CURRENT0)=U8(BINARY_VALUE);U8(OLD0)=U8(CURRENT0);
            if(U32(FOCUS)==0){if(index==7)native_settings_SetKeyTone(1,0);else native_settings_SetLanguage(1,0);}
            else if(U32(FOCUS)==1){if(index==7)native_settings_SetKeyTone(0,0);else native_settings_SetLanguage(0,0);}
        }else if(index==0||index==1||index==3||index==5||index==6||index==8||index==10)close=0;
        native_gui_SetInstantPaint(0);native_gui_ReleaseDC(dc);
        if(close)close_window(window);
        break;
    }
    case 0x10:{
        U32(KEYDOWN)=1;
        if(key==1||key==0x1c){U8(CURRENT0)=U8(OLD0);U8(CURRENT1)=U8(OLD1);}
        volatile DC *dc=native_gui_GetClientDC(window);native_gui_SelectFont((int)((unsigned)dc),(struct T_GUI_LogFont*)(U32(FONT)));native_gui_SetInstantPaint(1);
        if(option()==4){
            if(key==0x67){native_gui_SetFocus(SW(U32(SLIDER0),0));U32(FOCUS)=0;}
            else if(key==0x6c){native_gui_SetFocus(SW(U32(SLIDER1),0));U32(FOCUS)=1;}
            focus_markers((unsigned)dc);native_gui_SetInstantPaint(0);native_gui_ReleaseDC(dc);
            if(key==0x67||key==0x6c)return 0;
            /* The original non-focus path performs this release twice. */
        }
        native_gui_SetInstantPaint(0);native_gui_ReleaseDC(dc);break;
    }
    case 0x12:{
        if(!U32(KEYDOWN))return 0;
        U32(KEYDOWN)=0;
        if(key==1){close_window(window);break;}
        if(option()==10){
            if(key==0x69)native_gui_SendMessage(U32(EDIT),0x10,0x68,0);
            else if(key==0x6a)native_gui_SendMessage(U32(EDIT),0x10,0x6d,0);
            else if(key==0x1c){close_window(window);return 0;}
        }
        volatile DC *dc=native_gui_GetClientDC(window);native_gui_SelectFont((int)((unsigned)dc),(struct T_GUI_LogFont*)(U32(FONT)));native_gui_SetInstantPaint(1);background((unsigned)dc);
        unsigned index=option();
        if(index==7||index==9){
            if(key==0x69||key==0x67)U32(FOCUS)=0;
            else if(key==0x6a||key==0x6c)U32(FOCUS)=1;
            draw_binary((unsigned)dc,index);
            if(U32(FOCUS)==0)U32(BINARY_VALUE)=1;
            else if(U32(FOCUS)==1)U32(BINARY_VALUE)=0;
            U8(CURRENT0)=U8(BINARY_VALUE);
            if(index==7)native_settings_SetKeyTone(U32(BINARY_VALUE),0);
            else native_settings_SetLanguage(U8(CURRENT0),0);
            if(key==0x1c)U8(OLD0)=U8(CURRENT0);
        }
        native_gui_SetInstantPaint(0);native_gui_ReleaseDC(dc);
        if(key==0x1c)close_window(window);
        break;
    }
    case 0x66:finish_close(window);return 0;
    }
    return (unsigned)native_gui_DefaultMainWinProc(window,message,wp,lp);
}
