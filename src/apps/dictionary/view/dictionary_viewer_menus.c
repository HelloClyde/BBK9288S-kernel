/* SPDX-License-Identifier: Apache-2.0
 * Original seven-entry viewer menu and the single-entry delete popup.
 */
#include "native_dictionary_view_messages.h"
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_page_ram.h"
#include "native_dictionary_catalog_ram.h"
#include "native_dictionary_view_ram.h"
#include "native_screen_layout.h"
#include "native_dictionary_query_controllers.h"
#include "native_dictionary_source_control.h"
#include "native_dictionary_query_text.h"
#include "native_gui_frames.h"
#include "native_launcher_flow.h"

#define W(a) DICT_WORD(a)
#define B(a) DICT_BYTE(a)
enum { ROW=BBK_DICT_ROWS_ADDR(row), MENU=BBK_DICT_MENU_ADDR(action), ENABLED=BBK_DICT_MENU_ADDR(enabled), REGIONS=BBK_DICT_MENU_HITS,
       FLAGS=BBK_DICT_VIEW_ADDR(menu_flags), VIEW_FONT=BBK_DICT_MENU_ADDR(action_font), DELETE_FONT=BBK_DICT_MENU_ADDR(delete_font),
       DELETE_HIT=BBK_DICT_DELETE_HIT, DELETE_ACTION=BBK_DICT_MENU_ADDR(delete_selected) };

static void release_font(unsigned at)
{
    unsigned font=W(at);
    if(font){
        native_gui_DestroyLogFont((struct T_GUI_LogFont *)font);
        W(at)=0;
    }
}

static void draw_option(int dc,int line,int index,int active)
{
    if(!active)native_gui_SetTextColor((unsigned)dc,native_gui_GetSysPixelIndex(8));
    native_gui_TextOutLen(dc,line==0?2:1,3+20*line,
                         (const signed char *)(BBK_DICT_ERRORS_ROM(actions[0])+sizeof(native_app_rom_dictionary_errors.actions[0])*(unsigned)line),-1);
    if(active)B(ENABLED+(unsigned)index)=1;
    else native_gui_SetTextColor((unsigned)dc,native_gui_GetSysPixelIndex(16));
}

static void paint_actions(unsigned window)
{
    volatile DC *paint=native_gui_BeginPaint(window);
    int dc=(int)paint;
    release_font(VIEW_FONT);
    W(VIEW_FONT)=(unsigned)native_gui_SetHdcFont(dc,0);
    if(DICT_KIND<=9){
        unsigned flags=B(BBK_DICT_MENU_ADDR(attributes[1]));
        B(FLAGS+1)=(unsigned char)flags;
        if(flags&128)draw_option(dc,0,4,flags&2);
        flags=B(BBK_DICT_MENU_ADDR(attributes));
        B(FLAGS)=(unsigned char)flags;
        if(flags&128){
            draw_option(dc,1,0,flags&2);
            for(int i=2;i<=4;++i)draw_option(dc,i,i-1,B(FLAGS)&(1u<<i));
        }
        native_gui_TextOutLen(dc,1,103,(const signed char *)BBK_DICT_ERRORS_ROM(actions[5]),-1);
    }else{
        native_gui_SetTextColor((unsigned)dc,native_gui_GetSysPixelIndex(8));
        for(int i=0;i<6;++i)
            native_gui_TextOutLen(dc,1,3+20*i,(const signed char *)(BBK_DICT_ERRORS_ROM(actions[0])+sizeof(native_app_rom_dictionary_errors.actions[0])*(unsigned)i),-1);
        native_gui_SetTextColor((unsigned)dc,native_gui_GetSysPixelIndex(16));
    }
    native_gui_TextOutLen(dc,1,123,(const signed char *)BBK_DICT_ERRORS_ROM(actions[6]),-1);
    for(int y=20;y<=120;y+=20){
        native_gui_MoveTo(dc,0,y);
        native_gui_LineTo(dc,60,y);
    }
    for(unsigned i=0;i<7;++i){
        unsigned p=BBK_DICT_CONFIG_ROM(menu[0].bounds)+sizeof(struct NativeDictionaryMenuRegion)*i;
        int left=B(p);
        int top=B(p+1);
        int right=B(p+2);
        int bottom=B(p+3);
        native_gui_SetRect((volatile native_gui_rectangle *)(REGIONS+sizeof(native_dictionary_menu_hits[0])*i),left,top,right,bottom);
    }
    native_gui_EndPaint(window,paint);
}

DICT_FN(native_dictionary_ViewerMenuProc)
int native_dictionary_ViewerMenuProc(int window,int message,unsigned wp,unsigned lp)
{
    switch(message){
    case BBK_MSG_CREATE:{
        B(MENU)=0;
        for(unsigned i=0;i<5;++i)B(ENABLED+i)=0;
        if(W(ROW)==~0u)goto close;
        unsigned kind=DICT_KIND;
        if(kind>9)break;
        if(!(unsigned char)native_dictionary_ConfigureSource((const char *)BBK_DICT_VIEW_ADDR(current_path),kind,2))
            native_gui_SendMessage(window,BBK_MSG_CLOSE,0,0);
        native_dictionary_ReadText((int)W(ROW),(unsigned char *)BBK_DICT_MENU_ADDR(attributes),3,1);
        break;
    }
    case BBK_MSG_PAINT:paint_actions((unsigned)window);break;
    case BBK_MSG_LBUTTONUP:{
        unsigned hit=0;
        if(W(ROW)!=~0u){
            for(unsigned i=0;i<7;++i){
                const volatile Rect *rect=(const volatile Rect *)(REGIONS+sizeof(native_dictionary_menu_hits[0])*i);
                if(native_gui_PtInRect(rect,(short)lp,(int)lp>>16)){
                    hit=7-i;
                    break;
                }
            }
        }
        B(MENU)=(unsigned char)hit;
        goto close;
    }
    case BBK_MSG_KEYUP:
        if(wp!=BBK_SCANCODE_ESCAPE)break;
    close:
        native_gui_SendMessage(window,BBK_MSG_CLOSE,0,0);
        break;
    case BBK_MSG_KILLFOCUS:native_gui_PostMessage(window,BBK_MSG_CLOSE,0,0);break;
    case BBK_MSG_CLOSE:
        release_font(VIEW_FONT);
        native_gui_DestroyMainWindow((unsigned)window);
        native_gui_PostQuitMessage((unsigned)window);
        return 0;
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}

DICT_FN(native_dictionary_DeleteMenuProc)
int native_dictionary_DeleteMenuProc(int window,int message,unsigned wp,unsigned lp)
{
    switch(message){
    case BBK_MSG_CREATE:
        B(DELETE_ACTION)=0;
        native_gui_GetClientRect((unsigned)window,(unsigned *)DELETE_HIT);
        break;
    case BBK_MSG_PAINT:{
        volatile DC *dc=native_gui_BeginPaint((unsigned)window);
        release_font(DELETE_FONT);
        W(DELETE_FONT)=(unsigned)native_gui_SetHdcFont((int)dc,0);
        native_gui_TextOutLen((int)dc,2,3,(const signed char *)BBK_DICT_ERRORS_ROM(remove),-1);
        native_gui_EndPaint((unsigned)window,dc);
        break;
    }
    case BBK_MSG_LBUTTONUP:
        if(native_gui_PtInRect((const volatile Rect *)DELETE_HIT,(short)lp,(int)lp>>16))
            B(DELETE_ACTION)=1;
        native_gui_SendMessage(window,BBK_MSG_CLOSE,0,0);
        break;
    case BBK_MSG_KEYUP:
        if(wp==BBK_SCANCODE_ESCAPE)native_gui_SendMessage(window,BBK_MSG_CLOSE,0,0);
        else if(wp==BBK_SCANCODE_ENTER)B(DELETE_ACTION)=1;
        break;
    case BBK_MSG_KILLFOCUS:native_gui_PostMessage(window,BBK_MSG_CLOSE,0,0);break;
    case BBK_MSG_CLOSE:
        release_font(DELETE_FONT);
        native_gui_DestroyMainWindow((unsigned)window);
        native_gui_PostQuitMessage((unsigned)window);
        return 0;
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}

DICT_FN(native_dictionary_BuildDeleteMenu)
void native_dictionary_BuildDeleteMenu(volatile native_gui_main_create *out)
{
    out->style=BBK_WS_VISIBLE|BBK_WS_THINFRAME;
    out->exstyle=0;out->caption=BBK_DICT_CONFIG_ROM(empty);
    out->menu=0;out->icon=0;
    out->callback=native_dictionary_DeleteMenuProc;
    out->left=15;
    unsigned height=W(BBK_SCREEN_HEIGHT_ADDR);
    out->top=(int)(height-41u);
    out->right=57;out->bottom=(int)(height-21u);
    out->background=native_gui_GetSysPixelIndex(15);
    out->additional_data=0;out->host=DICT_WINDOW;
}

DICT_FN(native_dictionary_RunDeleteMenu)
int native_dictionary_RunDeleteMenu(int parent)
{
    (void)parent;
    native_gui_main_create create;
    native_message msg;
    native_dictionary_BuildDeleteMenu(&create);
    unsigned window=native_gui_CreateMainWindow(&create);
    while(native_gui_GetMessage(&msg,window)){
        native_gui_TranslateMessage(&msg);
        native_gui_DispatchMessage(&msg);
    }
    native_gui_MainWindowCleanup(window);
    return 1;
}

