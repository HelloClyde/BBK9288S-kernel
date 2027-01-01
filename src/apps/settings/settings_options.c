#include "native_option_images.h"
#include "native_preferences_rom.h"
#include "native_settings_resources.h"
#include "native_settings_windows.h"
#include "native_options_ram.h"
/* SPDX-License-Identifier: Apache-2.0
 * The original eleven-page options procedure. Input, live preview, cancel,
 * capture, painting and final persistence preserve their original order. */
#include "native_settings_record.h"
#include "settings_slider_abi.h"
#include "settings_config_abi.h"
#include "settings_option_helpers.h"
#include "basic_controls_abi.h"

#include "native_gui_text_calls.h"
#include "native_runtime_integer.h"

#define CURRENT0 ((unsigned)&BBK_OPTIONS_RAM.current[0])
#define CURRENT1 ((unsigned)&BBK_OPTIONS_RAM.current[1])
#define OLD0 ((unsigned)&BBK_OPTIONS_RAM.old[0])
#define OLD1 ((unsigned)&BBK_OPTIONS_RAM.old[1])
#define SLIDER0 (&BBK_OPTIONS_RAM.slider[0])
#define SLIDER1 (&BBK_OPTIONS_RAM.slider[1])
#define KEYDOWN ((unsigned)&BBK_OPTIONS_RAM.keydown)
#define MOUSEDOWN ((unsigned)&BBK_OPTIONS_RAM.mousedown)
#define EDIT ((unsigned)&BBK_OPTIONS_RAM.edit)
#define TEXT ((unsigned)OPTION_LABEL.label_storage)
#define POINT ((unsigned)&OPTION_LABEL.x)
#define RECT0 ((unsigned)&OPTION_GEOMETRY.single)
#define RECT1 ((unsigned)&OPTION_GEOMETRY.primary)
#define RECT2 ((unsigned)&OPTION_GEOMETRY.secondary)
#define THUMB ((unsigned)&OPTION_GEOMETRY.thumb)

static unsigned option(void){return U32(OPTION_LABEL.selection_address);}
static void close_window(unsigned window){native_gui_SendMessage(window,BBK_MSG_CLOSE,0,0);}
/* The option cells and the selected method are volatile. Each call
 * fetches its receiver again, including calls after a redraw. */
typedef SettingsSlider *volatile *OptionSliderSlot;
static void set_value(OptionSliderSlot slot,unsigned value)
{
    SettingsSlider *slider=*slot;
    SL(slider)->SetPos(slider,value);
}
static unsigned get_value(OptionSliderSlot slot)
{
    SettingsSlider *slider=*slot;
    return SL(slider)->GetPos(slider);
}
static void dispose(OptionSliderSlot slot)
{
    SettingsSlider *slider=*slot;
    if(slider)SL(slider)->Destroy(slider);
}
static void configure(OptionSliderSlot slot,unsigned minimum,unsigned maximum,unsigned step)
{
    SettingsSlider *slider=*slot;
    SL(slider)->SetRange(slider,minimum,maximum,1);
    set_value(slot,U8(CURRENT0));
    if(step){slider=*slot;SL(slider)->SetLineSize(slider,step);}
}
static SettingsSlider *create_slider(unsigned window,unsigned rect,unsigned id)
{return native_settings_CreateSlider(0,(const SettingsRectangle *)rect,0,(const SettingsRectangle *)THUMB,(const unsigned char *)BBK_OPTION_GRAPHIC(thumb),(const unsigned char *)BBK_OPTION_GRAPHIC(thumb_pressed),(int)window,id);}
static void text_out(unsigned dc,unsigned rect)
{native_gui_TextOutLen((int)(dc),(int)U32(rect),(int)(U32(rect+4)-20),(const signed char*)(TEXT),-1);}
static void format_label(unsigned index,unsigned second)
{
    unsigned value=U8(second?CURRENT1:CURRENT0),format;
    switch(index){
    case PREF_BACKLIGHT:format=value?BBK_PREF_TEXT(backlight_minutes):BBK_PREF_TEXT(backlight_always);break;
    case PREF_BRIGHTNESS:format=BBK_PREF_TEXT(brightness_value);break;
    case PREF_BROWSE:format=value?BBK_PREF_TEXT(browse_delay):BBK_PREF_TEXT(browse_manual);break;
    case PREF_VOLUME:format=second?BBK_PREF_TEXT(music_volume):BBK_PREF_TEXT(speech_volume);break;
    case PREF_SHUTDOWN:format=BBK_PREF_TEXT(shutdown_minutes);break;
    case PREF_STANDBY:format=BBK_PREF_TEXT(standby_minutes);break;
    case PREF_HANDWRITING:
        if(value==100){native_format_sprintf_words(TEXT,BBK_PREF_TEXT(handwriting_second));return;}
        format=BBK_PREF_TEXT(handwriting_tenths);value=(unsigned char)native_runtime_signed_divide(value,10);break;
    default:return;
    }
    native_format_sprintf_words(TEXT,format,value);
}
static void focus_markers(unsigned dc)
{
    unsigned focus=OPTION_LABEL.focus;if(focus==~0u)return;
    native_gui_PutSubImageArea((int)dc,90,(int)((unsigned)OPTION_GEOMETRY.primary.top-22),20,16,(unsigned char*)BBK_OPTION_GRAPHIC(volume_focus),focus?20:0,0);
    native_gui_PutSubImageArea((int)dc,90,(int)((unsigned)OPTION_GEOMETRY.secondary.top-22),20,16,(unsigned char*)BBK_OPTION_GRAPHIC(volume_focus),OPTION_LABEL.focus?0:20,0);
}
static void binary_point(void)
{
    native_settings_IndexPoint(POINT,U8(&OPTION_LABEL.focus),28,64,49,80,82,80,2);
}
static void draw_binary(unsigned dc,unsigned index)
{
    binary_point();unsigned x=OPTION_LABEL.x,y=OPTION_LABEL.y;
    native_gui_PutSubImageArea((int)dc,(int)x,(int)y,21,16,
        (unsigned char*)(index==PREF_KEY_TONE?BBK_OPTION_GRAPHIC(key_tone_layer):BBK_PREF_IMAGE(reminder_layer)),(int)x,(int)y);
}
static void background(unsigned dc)
{native_settings_DrawOptionBitmap(dc,0,0,0,0,(unsigned short)option());}
static unsigned point_index(unsigned x,unsigned y,unsigned volume,unsigned release)
{
    if(volume)return (unsigned)native_settings_PointIndex(x,y,(unsigned)OPTION_GEOMETRY.primary.left,(unsigned)OPTION_GEOMETRY.primary.top-20,
        (unsigned)OPTION_GEOMETRY.primary.right,(unsigned)OPTION_GEOMETRY.primary.bottom,(unsigned)OPTION_GEOMETRY.primary.right,(unsigned)OPTION_GEOMETRY.secondary.top-20,1,2,release?1:1);
    return (unsigned)native_settings_PointIndex(x,y,28,64,49,80,82,80,2,1,1);
}
static void apply_current(unsigned index)
{
    switch(index){
    case PREF_BACKLIGHT:native_settings_SetBacklight(U8(CURRENT0),0);break;
    case PREF_BRIGHTNESS:native_settings_SetBrightness(U8(CURRENT0),0);break;
    case PREF_BROWSE:native_settings_SetBrowse(U8(CURRENT0),0);break;
    case PREF_VOLUME:native_settings_SetPrimaryVolume(U8(CURRENT0),0);native_settings_SetSecondaryVolume(U8(CURRENT1),0);break;
    case PREF_SHUTDOWN:native_settings_SetAutoPower(U8(CURRENT0),0);break;
    case PREF_STANDBY:native_settings_SetAutoBacklight(U8(CURRENT0),0);break;
    case PREF_KEY_TONE:
        native_settings_SetKeyTone(U8(CURRENT0),0);
        /* Factory rollback falls directly into the language setter. */
        native_settings_SetLanguage(U8(CURRENT0),0);break;
    case PREF_HANDWRITING:native_settings_SetHandwrite(U8(CURRENT0),0);break;
    case PREF_REMINDER:native_settings_SetLanguage(U8(CURRENT0),0);break;
    }
}
static void finish_close(unsigned window)
{
    if(U8(OLD0)!=U8(CURRENT0)||U8(OLD1)!=U8(CURRENT1)){
        if(native_gui_MessageBox(0,(const signed char*)BBK_PREF_TEXT(save_question),
                                 (const signed char*)BBK_PREF_TEXT(save_caption),2)!=6){
            U8(CURRENT0)=U8(OLD0);U8(CURRENT1)=U8(OLD1);apply_current(option());
        }
    }
    unsigned index=option();
    if(index<=PREF_BRIGHTNESS||index==PREF_HANDWRITING||index==PREF_BROWSE ||
       index==PREF_SHUTDOWN||index==PREF_STANDBY)dispose(SLIDER0);
    else if(index==PREF_VOLUME){dispose(SLIDER0);dispose(SLIDER1);}
    if(U32(EDIT)){native_gui_DestroyControl(U32(EDIT));U32(EDIT)=0;}
    native_settings_WriteRecord((unsigned)&native_settings_Record);
    native_gui_DestroyLogFont((struct T_GUI_LogFont*)(OPTION_STATE.font));
    native_gui_DestroyMainWindow(window);native_gui_PostQuitMessage(window);
}

static void create_page(unsigned window)
{
    OPTION_LABEL.selection_address=native_gui_GetWindowAdditionalData(window);
    native_settings_OptionInit(window,U16(OPTION_LABEL.selection_address));
    if(option()==PREF_VERSION){
        char title[32];native_format_sprintf_words((unsigned)title,BBK_PREF_TEXT(version_format),BBK_PREF_TEXT(model),BBK_PREF_TEXT(version));
        native_gui_SetWindowCaption(window,(unsigned)title);
    }else native_gui_SetWindowCaption(window,BBK_PREF_ROW(title,option()));
    OPTION_STATE.font=(unsigned)native_gui_CreateLogFont((const signed char*)(0),(const signed char*)(BBK_PREF_TEXT(typeface)),(const signed char*)(BBK_PREF_TEXT(charset)),(signed char)(0x72),(signed char)(0x72),(signed char)(0x6e),(signed char)(0x63),(signed char)(0x6e),(signed char)(0x6e),12,0);
    volatile DC *dc=native_gui_GetClientDC(window);native_gui_SelectFont((int)((unsigned)dc),(struct T_GUI_LogFont*)(OPTION_STATE.font));
    background((unsigned)dc);native_gui_ReleaseDC(dc);
    OPTION_GEOMETRY.single.left=10;OPTION_GEOMETRY.single.right=150;OPTION_GEOMETRY.single.top=150;OPTION_GEOMETRY.single.bottom=190;
    OPTION_GEOMETRY.primary.left=10;OPTION_GEOMETRY.primary.right=140;OPTION_GEOMETRY.primary.top=40;OPTION_GEOMETRY.primary.bottom=80;
    OPTION_GEOMETRY.secondary.left=10;OPTION_GEOMETRY.secondary.right=140;OPTION_GEOMETRY.secondary.top=140;OPTION_GEOMETRY.secondary.bottom=180;
    OPTION_GEOMETRY.thumb.left=0;OPTION_GEOMETRY.thumb.right=20;OPTION_GEOMETRY.thumb.top=0;OPTION_GEOMETRY.thumb.bottom=24;
    if(option()==PREF_VERSION){
        U32(EDIT)=native_gui_CreateWindowEx(BBK_PREF_TEXT(view_class),BBK_PREF_TEXT(empty),BBK_WS_CHILD|BBK_WS_VISIBLE|BBK_WS_VSCROLL,0,0x22b,0,0,160,200,window,0);
        U8(native_gui_GetWindowAdditionalData(U32(EDIT))+30)=0;
        native_gui_SendMessage(U32(EDIT),PREF_MSG_LOAD_TEXT,16,BBK_PREF_TEXT(product_text));native_gui_SetFocus(U32(EDIT));
        U8(OLD0)=U8(CURRENT0);U8(OLD1)=U8(CURRENT1);return;
    }
    dc=native_gui_GetClientDC(window);native_gui_SetInstantPaint(1);
    unsigned index=option();
    switch(index){
    case PREF_BACKLIGHT:U8(CURRENT0)=native_settings_GetBacklight();U8(OLD0)=U8(CURRENT0);break;
    case PREF_BRIGHTNESS:U8(CURRENT0)=native_settings_GetBrightness();U8(OLD0)=U8(CURRENT0);break;
    case PREF_BROWSE:U8(CURRENT0)=native_settings_GetBrowse();U8(OLD0)=U8(CURRENT0);break;
    case PREF_SHUTDOWN:U8(CURRENT0)=native_settings_GetAutoPower();U8(OLD0)=U8(CURRENT0);break;
    case PREF_STANDBY:U8(CURRENT0)=native_settings_GetAutoBacklight();U8(OLD0)=U8(CURRENT0);break;
    case PREF_HANDWRITING:U8(CURRENT0)=native_settings_GetHandwrite();U8(OLD0)=U8(CURRENT0);break;
    case PREF_VOLUME:
        *SLIDER0=create_slider(window,RECT1,0);
        {SettingsSlider *slider=*SLIDER0;SL(slider)->SetRange(slider,0,U8(BBK_SETTINGS_LIMIT(primary_volume)),1);}
        U8(CURRENT0)=native_settings_GetPrimaryVolume();U8(OLD0)=U8(CURRENT0);set_value(SLIDER0,U8(CURRENT0));
        *SLIDER1=create_slider(window,RECT2,1);
        {SettingsSlider *slider=*SLIDER1;SL(slider)->SetRange(slider,0,U8(BBK_SETTINGS_LIMIT(secondary_volume)),1);}
        U8(CURRENT1)=native_settings_SecondaryVolumePercent();U8(OLD1)=U8(CURRENT1);set_value(SLIDER1,U8(CURRENT1));
        native_gui_SetFocus(SW(*SLIDER0,m_hwnd));OPTION_LABEL.focus=0;break;
    case PREF_KEY_TONE:
        OPTION_STATE.value=native_settings_GetKeyTone();U8(CURRENT0)=U8(&OPTION_STATE.value);U8(OLD0)=U8(CURRENT0);
        OPTION_LABEL.focus=OPTION_STATE.value?0:1;draw_binary((unsigned)dc,index);break;
    case PREF_REMINDER:
        OPTION_STATE.value=(unsigned char)native_settings_GetLanguage();U8(CURRENT0)=U8(&OPTION_STATE.value);U8(OLD0)=U8(CURRENT0);
        OPTION_LABEL.focus=OPTION_STATE.value?0:1;draw_binary((unsigned)dc,index);break;
    }
    if(index==PREF_BACKLIGHT||index==PREF_BRIGHTNESS||index==PREF_BROWSE ||
       index==PREF_SHUTDOWN||index==PREF_STANDBY||index==PREF_HANDWRITING){
        *SLIDER0=create_slider(window,RECT0,0);
        unsigned minimum=index==PREF_HANDWRITING?20:(index==PREF_SHUTDOWN||index==PREF_STANDBY?1:0);
        unsigned limit=index==PREF_BACKLIGHT ? BBK_SETTINGS_LIMIT(backlight) :
                       index==PREF_BRIGHTNESS ? BBK_SETTINGS_LIMIT(brightness) :
                       index==PREF_BROWSE ? BBK_SETTINGS_LIMIT(browse) :
                       index==PREF_SHUTDOWN ? BBK_SETTINGS_LIMIT(auto_power) :
                       index==PREF_STANDBY ? BBK_SETTINGS_LIMIT(auto_backlight) :
                                  BBK_SETTINGS_LIMIT(handwrite);
        configure(SLIDER0,minimum,U8(limit),index==PREF_HANDWRITING?10:0);
        format_label(index,0);text_out((unsigned)dc,RECT0);native_gui_SetFocus(SW(*SLIDER0,m_hwnd));
    }
    U8(OLD1)=U8(CURRENT1);native_gui_SetInstantPaint(0);native_gui_ReleaseDC(dc);
}

static void paint_page(unsigned window)
{
    volatile DC *dc=native_gui_BeginPaint(window);native_gui_SelectFont((int)((unsigned)dc),(struct T_GUI_LogFont*)(OPTION_STATE.font));background((unsigned)dc);
    unsigned index=option();
    if(index==PREF_BACKLIGHT||index==PREF_BRIGHTNESS||index==PREF_BROWSE ||
       index==PREF_SHUTDOWN||index==PREF_STANDBY||index==PREF_HANDWRITING){
        format_label(index,0);text_out((unsigned)dc,RECT0);set_value(SLIDER0,U8(CURRENT0));
    }else if(index==PREF_VOLUME){
        format_label(index,0);text_out((unsigned)dc,RECT1);set_value(SLIDER0,U8(CURRENT0));
        format_label(index,1);text_out((unsigned)dc,RECT2);set_value(SLIDER1,U8(CURRENT1));focus_markers((unsigned)dc);
    }else if(index==PREF_KEY_TONE||index==PREF_REMINDER){OPTION_LABEL.focus=OPTION_STATE.value?0:1;draw_binary((unsigned)dc,index);}
    native_gui_EndPaint(window,dc);
}

static void slider_changed(unsigned window)
{
    volatile DC *dc=native_gui_GetClientDC(window);
    struct T_GUI_LogFont *temporary_font=native_gui_SetHdcFont((int)(unsigned)dc,0);
    unsigned index=option();
    if(index==PREF_BACKLIGHT||index==PREF_BRIGHTNESS||index==PREF_BROWSE||index==PREF_VOLUME ||
       index==PREF_SHUTDOWN||index==PREF_STANDBY||index==PREF_HANDWRITING){
        unsigned value=get_value(SLIDER0);
        if(index==PREF_HANDWRITING)value=native_runtime_map_divide(value,10)*10;
        U8(CURRENT0)=value;format_label(index,0);
        native_gui_SetInstantPaint(1);text_out((unsigned)dc,index==PREF_VOLUME?RECT1:RECT0);native_gui_SetInstantPaint(0);
        if(index==PREF_BRIGHTNESS){if(U8(CURRENT0)!=(unsigned char)native_settings_GetBrightness())native_settings_SetBrightness(U8(CURRENT0),0);}
        else if(index==PREF_VOLUME)native_settings_SetPrimaryVolume(U8(CURRENT0),0);
        else if(index==PREF_BACKLIGHT)native_settings_SetBacklight(U8(CURRENT0),0);
        else if(index==PREF_BROWSE)native_settings_SetBrowse(U8(CURRENT0),0);
        else if(index==PREF_SHUTDOWN)native_settings_SetAutoPower(U8(CURRENT0),0);
        else if(index==PREF_STANDBY)native_settings_SetAutoBacklight(U8(CURRENT0),0);
        else native_settings_SetHandwrite(U8(CURRENT0),0);
        if(index==PREF_VOLUME){
            U8(CURRENT1)=get_value(SLIDER1);format_label(index,1);
            native_gui_SetInstantPaint(1);text_out((unsigned)dc,RECT2);native_gui_SetInstantPaint(0);
            native_settings_SetSecondaryVolume(U8(CURRENT1),0);focus_markers((unsigned)dc);
        }
    }
    native_gui_ReleaseDC(dc);native_gui_DestroyLogFont(temporary_font);
}

FN(native_settings_OptionsProc)
int native_settings_OptionsProc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    unsigned key=(unsigned short)wp;
    switch(message){
    case BBK_MSG_CREATE:create_page(window);break;
    case BBK_MSG_PAINT:paint_page(window);break;
    case PREF_MSG_HELP:settings_backend_Help(window,U32((unsigned)&BBK_OPTIONS_RAM.help[0]+option()*4));break;
    case BBK_MSG_HSCROLL:slider_changed(window);break;
    case BBK_MSG_SETFOCUS:
        if(option()==PREF_VOLUME){U8(CURRENT0)=native_settings_GetPrimaryVolume();U8(CURRENT1)=native_settings_SecondaryVolumePercent();}
        native_gui_InvalidateRect(window,0,1);break;
    case BBK_MSG_LBUTTONDOWN:{
        U32(MOUSEDOWN)=1;unsigned x=(unsigned short)lp,y=lp>>16;
        volatile DC *dc=native_gui_GetClientDC(window);native_gui_SetInstantPaint(1);
        if(option()==PREF_VOLUME){
            unsigned old=OPTION_LABEL.focus;OPTION_LABEL.focus=point_index(x,y,1,0);
            if(OPTION_LABEL.focus==~0u)OPTION_LABEL.focus=old;
            else{
                native_gui_SetFocus(SW(*(OPTION_LABEL.focus?SLIDER1:SLIDER0),m_hwnd));
                focus_markers((unsigned)dc);
            }
        }
        native_gui_ReleaseDC(dc);native_gui_SetInstantPaint(0);break;
    }
    case BBK_MSG_LBUTTONUP:{
        if(!U32(MOUSEDOWN))return 1;
        U32(MOUSEDOWN)=0;OPTION_RELEASE_WORD=1;
        unsigned x=(unsigned short)lp,y=lp>>16,close=1;
        volatile DC *dc=native_gui_GetClientDC(window);native_gui_SelectFont((int)((unsigned)dc),(struct T_GUI_LogFont*)(OPTION_STATE.font));native_gui_SetInstantPaint(1);
        unsigned index=option();
        if(index==PREF_VOLUME){
            unsigned old=OPTION_LABEL.focus;OPTION_LABEL.focus=point_index(x,y,1,1);close=0;
            if(OPTION_LABEL.focus==~0u)OPTION_LABEL.focus=old;
        }else if(index==PREF_KEY_TONE||index==PREF_REMINDER){
            OPTION_LABEL.focus=point_index(x,y,0,1);
            if(OPTION_LABEL.focus==~0u){native_gui_ReleaseDC(dc);return 0;}
            binary_point();background((unsigned)dc);
            unsigned px=OPTION_LABEL.x,py=OPTION_LABEL.y;
            native_gui_PutSubImageArea((int)(unsigned)dc,(int)px,(int)py,21,16,(unsigned char*)(index==PREF_KEY_TONE?BBK_OPTION_GRAPHIC(key_tone_layer):BBK_PREF_IMAGE(reminder_layer)),(int)px,(int)py);
            OPTION_STATE.value=(OPTION_LABEL.focus&1)?0:1;U8(CURRENT0)=U8(&OPTION_STATE.value);U8(OLD0)=U8(CURRENT0);
            if(OPTION_LABEL.focus==0){if(index==PREF_KEY_TONE)native_settings_SetKeyTone(1,0);else native_settings_SetLanguage(1,0);}
            else if(OPTION_LABEL.focus==1){if(index==PREF_KEY_TONE)native_settings_SetKeyTone(0,0);else native_settings_SetLanguage(0,0);}
        }else if(index==PREF_BACKLIGHT||index==PREF_BRIGHTNESS||index==PREF_BROWSE ||
       index==PREF_SHUTDOWN||index==PREF_STANDBY||index==PREF_HANDWRITING||index==PREF_VERSION)close=0;
        native_gui_SetInstantPaint(0);native_gui_ReleaseDC(dc);
        if(close)close_window(window);
        break;
    }
    case BBK_MSG_KEYDOWN:{
        U32(KEYDOWN)=1;
        if(key==BBK_SCANCODE_ESCAPE||key==BBK_SCANCODE_ENTER){U8(CURRENT0)=U8(OLD0);U8(CURRENT1)=U8(OLD1);}
        volatile DC *dc=native_gui_GetClientDC(window);native_gui_SelectFont((int)((unsigned)dc),(struct T_GUI_LogFont*)(OPTION_STATE.font));native_gui_SetInstantPaint(1);
        if(option()==PREF_VOLUME){
            if(key==BBK_SCANCODE_CURSORBLOCKUP){native_gui_SetFocus(SW(*SLIDER0,m_hwnd));OPTION_LABEL.focus=0;}
            else if(key==BBK_SCANCODE_CURSORBLOCKDOWN){native_gui_SetFocus(SW(*SLIDER1,m_hwnd));OPTION_LABEL.focus=1;}
            focus_markers((unsigned)dc);native_gui_SetInstantPaint(0);native_gui_ReleaseDC(dc);
            if(key==BBK_SCANCODE_CURSORBLOCKUP||key==BBK_SCANCODE_CURSORBLOCKDOWN)return 0;
            /* The original non-focus path performs this release twice. */
        }
        native_gui_SetInstantPaint(0);native_gui_ReleaseDC(dc);break;
    }
    case PREF_MSG_KEYUP:{
        if(!U32(KEYDOWN))return 0;
        U32(KEYDOWN)=0;
        if(key==BBK_SCANCODE_ESCAPE){close_window(window);break;}
        if(option()==PREF_VERSION){
            if(key==BBK_SCANCODE_CURSORBLOCKLEFT)native_gui_SendMessage(U32(EDIT),BBK_MSG_KEYDOWN,BBK_SCANCODE_PAGEUP,0);
            else if(key==BBK_SCANCODE_CURSORBLOCKRIGHT)native_gui_SendMessage(U32(EDIT),BBK_MSG_KEYDOWN,BBK_SCANCODE_PAGEDOWN,0);
            else if(key==BBK_SCANCODE_ENTER){close_window(window);return 0;}
        }
        volatile DC *dc=native_gui_GetClientDC(window);native_gui_SelectFont((int)((unsigned)dc),(struct T_GUI_LogFont*)(OPTION_STATE.font));native_gui_SetInstantPaint(1);background((unsigned)dc);
        unsigned index=option();
        if(index==PREF_KEY_TONE||index==PREF_REMINDER){
            if(key==BBK_SCANCODE_CURSORBLOCKLEFT||key==BBK_SCANCODE_CURSORBLOCKUP)OPTION_LABEL.focus=0;
            else if(key==BBK_SCANCODE_CURSORBLOCKRIGHT||key==BBK_SCANCODE_CURSORBLOCKDOWN)OPTION_LABEL.focus=1;
            draw_binary((unsigned)dc,index);
            if(OPTION_LABEL.focus==0)OPTION_STATE.value=1;
            else if(OPTION_LABEL.focus==1)OPTION_STATE.value=0;
            U8(CURRENT0)=U8(&OPTION_STATE.value);
            if(index==PREF_KEY_TONE)native_settings_SetKeyTone(OPTION_STATE.value,0);
            else native_settings_SetLanguage(U8(CURRENT0),0);
            if(key==BBK_SCANCODE_ENTER)U8(OLD0)=U8(CURRENT0);
        }
        native_gui_SetInstantPaint(0);native_gui_ReleaseDC(dc);
        if(key==BBK_SCANCODE_ENTER)close_window(window);
        break;
    }
    case BBK_MSG_CLOSE:finish_close(window);return 0;
    }
    return (unsigned)native_gui_DefaultMainWinProc(window,message,wp,lp);
}

__attribute__((used,aligned(4),section(".bss.native_option_label")))
volatile struct OptionLabelState native_option_label;

__attribute__((used,aligned(4),section(".bss.native_option_release_word")))
volatile unsigned native_option_release_word;

__attribute__((used,aligned(4),section(".bss.native_option_state")))
volatile struct OptionValueState native_option_state;

__attribute__((used,aligned(4),section(".bss.native_option_geometry")))
volatile struct OptionGeometry native_option_geometry;
