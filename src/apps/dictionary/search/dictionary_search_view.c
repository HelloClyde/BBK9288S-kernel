/* SPDX-License-Identifier: Apache-2.0
 * 02044878, 0204504e, 020454a8. The edit and list dialogs share the
 * caller's message triple, but have distinct completion and font slots.
 */
#include "native_dictionary_labels_rom.h"
#include "native_power_display_ram.h"
#include "native_dictionary_event_ram.h"
#include "native_dictionary_interaction_ram.h"
#include "native_dictionary_page_ram.h"
#include "native_dictionary_search_ram.h"
#include "native_dictionary_panel_ram.h"
#include "native_dictionary_catalog_ram.h"
#include "native_dictionary_view_ram.h"
#include "native_dictionary_query_controllers.h"
#include "native_dictionary_viewer.h"
#include "native_dictionary_external_source.h"
#include "native_dictionary_key_list.h"
#include "native_gui_ime.h"
#include "native_gui_window_lifecycle_api.h"
int native_dictionary_SearchSources(unsigned,unsigned char);

#define W(a) DICT_WORD(a)
#define B(a) DICT_BYTE(a)
#define H(a) (*(volatile unsigned short *)(unsigned)(a))
enum {
    EDIT=BBK_DICT_SESSION(edit), LIST=BBK_DICT_SESSION(list), SAVED=BBK_DICT_SESSION(message), COUNT=BBK_DICT_SESSION(count),
    QUERY=BBK_DICT_SESSION(request.query), RELOAD=BBK_DICT_SESSION(request.reload), IME=BBK_DICT_SEARCH_OPTIONS(ime), SEARCHING=BBK_DICT_SEARCH_OPTIONS(searching),
    PENDING=BBK_DICT_SEARCH_OPTIONS(pending), SUBMITTED=BBK_DICT_SEARCH_OPTIONS(submitted), EDIT_FONT=BBK_DICT_SEARCH_OPTIONS(edit_font),
    WIDE=BBK_DICT_SEARCH_OPTIONS(wide), REJECTED=BBK_DICT_SEARCH_OPTIONS(rejected), LIST_FONT=BBK_DICT_SEARCH_OPTIONS(list_font),
    SELECTION=BBK_DICT_SEARCH_OPTIONS(selection), ACCEPTED=BBK_DICT_SEARCH_OPTIONS(accepted), OVERFLOW=BBK_DICT_RESULTS_RAM(overflow)
};

static void remember(int message,unsigned wp,unsigned lp)
{
    W(SAVED)=message;
    W(BBK_DICT_SESSION(wp))=wp;
    W(BBK_DICT_SESSION(lp))=lp;
}

static void dismiss(int window,int message,unsigned wp,unsigned lp)
{
    remember(message,wp,lp);
    native_gui_PostMessage(window,0x66,0,0);
}

static void release_font(unsigned at)
{
    struct T_GUI_LogFont *font=(struct T_GUI_LogFont *)W(at);
    if(font){
        native_gui_DestroyLogFont(font);
        W(at)=0;
    }
}

static unsigned edit_length(void)
{
    return (unsigned char)native_gui_SendMessage(W(EDIT),0x132,0,0);
}

static void backspace(void)
{
    native_gui_SendMessage(W(EDIT),0x10,14,0);
}

/* A pending IME replacement is only allowed to erase one character.
 * The two filters use different limits and distinguish low-byte ASCII
 * from the full character value at the same tests as the original. */
static int allow_character(unsigned key)
{
    unsigned char text[100];
    native_runtime_memset((unsigned)text,0,100);
    if(!native_gui_SendMessage(W(EDIT),0xf0dc,0,0) && key==' ')return 0;
    unsigned length=edit_length();
    native_gui_SendMessage(W(EDIT),0x133,length,(unsigned)text);
    int ime=native_gui_GetCurIme();
    int ascii=(unsigned char)key<=0x7f;
    int letter=key-'a'<=25u || key-'A'<=25u;
    int symbol=key==' ' || key=='?' || key=='*';
    if(length && ime!=128 && ime!=64){
        if(text[0]>0x80){
            if(letter || key==' ')return 0;
        }else if(key>0x80)return 0;
    }
    switch(ime){
    case 1:
        if(!ascii || (!length && key==' ') || !(letter || symbol))return 0;
        return edit_length()<=99;
    case 2: case 4: case 8:
        if(ascii && (letter || symbol))return 0;
        return edit_length()<=39 || key<=0x80;
    case 64: case 128:
        break;
    default:return 1;
    }
    unsigned count=edit_length();
    B(WIDE)=count ? text[0]>0x80 : !ascii;
    if(B(WIDE)){
        if(count>39 && key>0x80){
            if(B(PENDING) && !B(REJECTED) && !B(OVERFLOW)){
                backspace();
                B(PENDING)=0;
            }else{
                B(OVERFLOW)=1;
                return 0;
            }
        }else B(OVERFLOW)=0;
        if(ascii){
            if(letter || symbol)goto reject;
            return 1;
        }
    }else{
        if(count>99 && (!B(PENDING) || B(REJECTED)))return 0;
        if(!ascii)goto reject;
        if(!length && key==' ')return 0;
        if(!(letter || symbol || key==8 || key==10 || key==27))goto reject;
    }
    if(B(PENDING)){
        if(!B(REJECTED))backspace();
        else B(REJECTED)=0;
        B(PENDING)=0;
    }else B(REJECTED)=0;
    return 1;
reject:
    B(REJECTED)=1;
    return 0;
}

DICT_FN(native_dictionary_SearchViewProc)
int native_dictionary_SearchViewProc(int window,int message,unsigned wp,unsigned lp)
{
    switch(message){
    case 0x60:
        B(REJECTED)=0;
        W(EDIT)=native_gui_CreateWindowEx(BBK_DICT_SEARCH_ROM(edit_class),BBK_DICT_SEARCH_ROM(empty),0x8000000,0,0xb4,
                                          34,2,119,19,window,0);
        native_gui_SetImeFilter(0x1cf);
        native_gui_SetCurIme(W(IME));
        native_gui_OpenImeWindow(window);
        native_gui_SendMessage(W(EDIT),0x134,0,W(QUERY));
        break;
    case 0xb1:{
        volatile DC *dc=native_gui_BeginPaint(window);
        release_font(EDIT_FONT);
        W(EDIT_FONT)=(unsigned)native_gui_SetHdcFont((int)dc,0);
        native_gui_TextOutLen((int)dc,1,5,(const signed char *)BBK_DICT_SEARCH_ROM(prompt),5);
        native_gui_TextOutLen((int)dc,5,40,(const signed char *)BBK_DICT_SEARCH_ROM(hint_input),-1);
        native_gui_TextOutLen((int)dc,5,60,(const signed char *)BBK_DICT_SEARCH_ROM(hint_english),-1);
        native_gui_TextOutLen((int)dc,5,80,(const signed char *)BBK_DICT_SEARCH_ROM(hint_chinese),-1);
        native_gui_SetFocus(W(EDIT));
        native_gui_EndPaint(window,dc);
        break;
    }
    case 0x11:
        if(!allow_character(wp))return 0;
        break;
    case 0x10:
        if(wp==14){
            B(PENDING)=lp==255;
            if(lp==255)return 0;
        }else if(wp==1)dismiss(window,message,wp,lp);
        else if(wp==28){
            unsigned length=edit_length();
            if(length){
                unsigned focus=native_gui_GetFocus();
                if(focus==W(EDIT)){
                    B(SUBMITTED)=1;
                    native_gui_SendMessage(focus,0x133,length,W(QUERY));
                    dismiss(window,message,wp,lp);
                }
            }
        }else if(wp==0x69){
            unsigned char scratch[200];
            native_runtime_memset((unsigned)scratch,0,100);
            native_runtime_memset((unsigned)scratch+100,0,100);
            if(edit_length()){
                backspace();
                B(REJECTED)=1;
                return 0;
            }
        }
        break;
    case 0x7fd:
        native_gui_Help(window,(unsigned char *)W(BBK_DICT_HELP_TEXT));
        break;
    case 0x7fe:
        B(SUBMITTED)=1;
        dismiss(window,message,wp,lp);
        break;
    case 0x66:{
        if(!B(SUBMITTED))remember(16,1,lp);
        else B(SUBMITTED)=0;
        W(IME)=native_gui_GetCurIme();
        native_gui_messagebox_CloseIME();
        unsigned status=PWR_WINDOW;
        if(status)native_gui_SendMessage(status,0x7f7,0,0);
        native_gui_DestroyLogFont((struct T_GUI_LogFont *)W(EDIT_FONT));
        W(EDIT_FONT)=0;
        native_gui_DestroyControl(W(EDIT));
        native_gui_DestroyMainWindow(window);
        native_gui_PostQuitMessage(window);
        return 0;
    }
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}

DICT_FN(native_dictionary_FillSelectedSearch)
unsigned native_dictionary_FillSelectedSearch(int window,unsigned list,const unsigned char *query)
{
    (void)window;
    unsigned char text[120],formatted[120];
    native_runtime_memset((unsigned)text,0,120);
    native_runtime_memset((unsigned)formatted,0,120);
    B(BBK_DICT_SESSION(language))=B((unsigned)query)>0x80;
    native_gui_SendMessage(list,0xf184,0,0);
    int reload=H(RELOAD)==1;
    if(reload){
        unsigned storage=W(BBK_DICT_SESSION(storage));
        W(BBK_DICT_SESSION(request.output))=storage;
        native_runtime_memset(storage,0,9000);
        B(SEARCHING)=1;
        int count=native_dictionary_SearchSources(BBK_DICT_SESSION(request),B(BBK_DICT_SESSION(language)));
        W(COUNT)=count;
        if(!count){
            native_gui_ShowWindow(list,0);
            B(SEARCHING)=0;
            return B(COUNT);
        }
    }
    unsigned p=W(BBK_DICT_SESSION(text));
    for(unsigned char i=0;i<(int)W(COUNT);++i){
        unsigned char length=0;
        while(B(p)){++length;++p;}
        native_runtime_memset((unsigned)text,0,120);
        native_runtime_strncpy((unsigned)text,p-length,length);
        ++p;
        if(text[0]){
            native_dictionary_FormatListText(formatted,text);
            native_gui_SendMessage(list,0xf180,0,(unsigned)formatted);
        }
    }
    native_gui_SendMessage(list,0xf19e,0,0);
    if(reload)B(SEARCHING)=0;
    return B(COUNT);
}

static void choose(int window,int message,unsigned wp,unsigned lp)
{
    unsigned char index=(unsigned char)native_gui_SendMessage(W(LIST),0xf19f,0,0);
    B(SELECTION)=index;
    unsigned kind=B(W(BBK_DICT_SESSION(request.kinds))+2u*index);
    DICT_KIND=kind;
    unsigned count;
    if(kind>9){
        native_runtime_strcpy(BBK_DICT_VIEW_ADDR(current_path),W(BBK_DICT_VIEW_SOURCE(external_paths))+256u*(kind-10));
        native_dictionary_OpenExternalSource((const char *)BBK_DICT_VIEW_ADDR(current_path),0);
        count=W(BBK_DICT_EXTERNAL(records[0].word24));
    }else{
        native_runtime_strcpy(BBK_DICT_VIEW_ADDR(current_path),W(BBK_DICT_CATALOG_ADDR(source_paths)+4u*DICT_KIND));
        count=native_dictionary_SourceCount(DICT_KIND);
    }
    W(BBK_DICT_ROWS_ADDR(entry_count))=count;
    index=B(SELECTION);
    W(BBK_DICT_ROWS_ADDR(row))=W(W(BBK_DICT_SESSION(request.rows))+4u*index);
    B(ACCEPTED)=1;
    dismiss(window,message,wp,lp);
}

DICT_FN(native_dictionary_SelectedSearchProc)
int native_dictionary_SelectedSearchProc(int window,int message,unsigned wp,unsigned lp)
{
    /* R9 is caller-saved. Preserve the incoming LP for default dispatch,
     * including Esc and 0x7fe after posting the independent close event.
     * With this explicit spill, C33 cannot delay saving it until after
     * dismiss has already used R9 for the zero close-event payload. */
    volatile unsigned original_lp=lp;
    switch(message){
    case 0x60:{
        unsigned list=native_gui_CreateWindowEx(BBK_DICT_SEARCH_ROM(list_class),BBK_DICT_SEARCH_ROM(empty),0x8188001,0,
                                                 60,1,2,158,180,window,0);
        W(LIST)=list;
        native_dictionary_FillSelectedSearch(window,list,(const unsigned char *)W(QUERY));
        if(!H(RELOAD))native_gui_SendMessage(W(LIST),0xf19e,B(SELECTION),0);
        break;
    }
    case 0xb1:{
        char text[52];
        native_runtime_memset((unsigned)text,0,50);
        volatile DC *dc=native_gui_BeginPaint(window);
        release_font(LIST_FONT);
        W(LIST_FONT)=(unsigned)native_gui_SetHdcFont((int)dc,0);
        if(!W(COUNT))native_gui_TextOutLen((int)dc,10,30,(const signed char *)BBK_DICT_SEARCH_ROM(no_match),-1);
        else{
            unsigned char index=(unsigned char)((unsigned)native_gui_SendMessage(W(LIST),0xf19f,0,0)+1u);
            native_runtime_sprintf(text,(const char *)BBK_DICT_SEARCH_ROM(position),index,W(COUNT));
            native_gui_TextOutLen((int)dc,24,185,(const signed char *)text,-1);
            native_gui_SetFocus(W(LIST));
        }
        native_gui_EndPaint(window,dc);
        break;
    }
    case 0x10:
        if(wp==1)dismiss(window,message,wp,lp);
        else if(wp==28 && W(COUNT))choose(window,message,wp,lp);
        break;
    case 0x120:
        if((unsigned short)wp==60){
            if((wp>>16)==7 && W(COUNT))choose(window,message,wp,lp);
            native_gui_UpdateWindow(window,1);
        }else if((unsigned short)wp==1)native_gui_UpdateWindow(window,1);
        break;
    case 0x7fd:
        native_gui_Help(window,(unsigned char *)W(BBK_DICT_HELP_TEXT));
        break;
    case 0x7fe:
        B(ACCEPTED)=1;
        dismiss(window,message,wp,lp);
        break;
    case 0x66:
        if(!B(ACCEPTED))remember(16,1,lp);
        else B(ACCEPTED)=0;
        release_font(LIST_FONT);
        native_gui_DestroyControl(W(LIST));
        native_gui_DestroyMainWindow(window);
        native_gui_PostQuitMessage(window);
        return 0;
    }
    return native_gui_DefaultMainWinProc(window,message,wp,original_lp);
}

__attribute__((used,aligned(4),section(".bss.native_dictionary_popup_ram")))
__typeof__(native_dictionary_popup_ram) native_dictionary_popup_ram;
_Static_assert(sizeof(native_dictionary_popup_ram)==20484,"native_dictionary_popup_ram extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_search_options")))
__typeof__(native_dictionary_search_options) native_dictionary_search_options;
_Static_assert(sizeof(native_dictionary_search_options)==76,"native_dictionary_search_options extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_search_session")))
__typeof__(native_dictionary_search_session) native_dictionary_search_session;
_Static_assert(sizeof(native_dictionary_search_session)==152,"native_dictionary_search_session extent");
