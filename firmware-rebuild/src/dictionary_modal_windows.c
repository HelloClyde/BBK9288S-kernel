/* SPDX-License-Identifier: Apache-2.0
 * Original 9288S dictionary window descriptors, result rows and modal loops.
 * Each non-default window procedure is a typed provider. The search and
 * result families use different message areas and different cleanup rules.
 */
#include "native_dictionary_view_messages.h"
#include "native_gui_window_calls.h"
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_event_ram.h"
#include "native_dictionary_interaction_ram.h"
#include "native_dictionary_page_ram.h"
#include "native_dictionary_search_ram.h"
#include "native_dictionary_panel_ram.h"
#include "native_dictionary_catalog_ram.h"
#include "native_dictionary_view_ram.h"
#include "native_screen_layout.h"
#include "native_dictionary_query_controllers.h"
#include "native_dictionary_viewer.h"
#include "native_dictionary_source_selector.h"
#include "native_dictionary_external_source.h"

int native_dictionary_SearchViewProc(int,int,unsigned,unsigned);
int native_dictionary_SelectedSearchProc(int,int,unsigned,unsigned);
int native_dictionary_ResultViewProc(int,int,unsigned,unsigned);
int native_dictionary_TextViewProc(int,int,unsigned,unsigned);
int native_dictionary_ViewerMenuProc(int,int,unsigned,unsigned);
int native_dictionary_SourceMenuProc(int,int,unsigned,unsigned);
int native_dictionary_CollectionMenuProc(int,int,unsigned,unsigned);

#define W(a) DICT_WORD(a)
#define B(a) DICT_BYTE(a)
#define H(a) (*(volatile unsigned short *)(unsigned)(a))
enum { RESULT_MSG=BBK_DICT_MODAL(message), SEARCH_MSG=BBK_DICT_SESSION(message), SNAPSHOT=BBK_DICT_TEXT_RAM(snapshot),
       TEXT_VIEW=BBK_DICT_TEXT_RAM(view), TEXT_WIN=BBK_DICT_HANDLES(text_window), RESULT_VIEW=BBK_DICT_LIST(result_view) };

/* The search session embeds the same three words at a different address.
 * Derive the byte offsets from the record and keep volatile read order.
 * They remain two distinct owners, so there is no struct-pointer alias. */
#define SAVED_OFFSET(m) __builtin_offsetof(struct NativeDictionaryModalResult,m)
_Static_assert(SAVED_OFFSET(message)==0 &&
               BBK_DICT_SESSION(message)+SAVED_OFFSET(wp)==BBK_DICT_SESSION(wp) &&
               BBK_DICT_SESSION(message)+SAVED_OFFSET(lp)==BBK_DICT_SESSION(lp),
               "search and result event fields");
static inline void post_saved(int parent,unsigned at)
{
    int message=(int)W(at+SAVED_OFFSET(message));
    unsigned wp=W(at+SAVED_OFFSET(wp));
    unsigned lp=W(at+SAVED_OFFSET(lp));
    native_gui_PostMessage(parent,message,wp,lp);
}
#undef SAVED_OFFSET

static void run_window(native_gui_main_create *create)
{
    native_message msg;
    unsigned window=native_gui_CreateMainWindow(create);
    while(native_gui_GetMessage(&msg,window)){
        native_gui_TranslateMessage(&msg);
        native_gui_DispatchMessage(&msg);
    }
    native_gui_MainWindowCleanup(window);
}

static inline void descriptor(volatile native_gui_main_create *out,unsigned style,
                              unsigned caption,native_proc4 proc)
{
    out->style=style;
    out->exstyle=0;
    out->caption=caption;
    out->menu=0;
    out->icon=0;
    out->callback=proc;
}

static inline void finish(volatile native_gui_main_create *out)
{
    out->background=native_gui_GetSysPixelIndex(15);
    out->additional_data=0;
    out->host=0;
}

static inline void fullscreen(volatile native_gui_main_create *out)
{
    out->left=0;out->top=0;
    out->right=(int)W(BBK_SCREEN_WIDTH_ADDR);
    out->bottom=(int)(W(BBK_SCREEN_HEIGHT_ADDR)-21u);
    finish(out);
}

DICT_FN(native_dictionary_BuildSearchWindow)
void native_dictionary_BuildSearchWindow(volatile native_gui_main_create *out)
{
    descriptor(out,0x28000000,BBK_DICT_SEARCH_ROM(empty),native_dictionary_SourceSelectorProc);
    fullscreen(out);
}

static int search_window(int parent,native_dictionary_search *state,int first)
{
    /* Read mode twice as on the original. The activation word below
     * is sampled only through its low half, unlike the owned search frame. */
    const volatile native_dictionary_search *input=state;
    W(BBK_DICT_SESSION(caller))=(unsigned)state;
    if(first)W(BBK_DICT_SESSION(count))=0;
    B(BBK_DICT_SESSION(language))=input->mode;
    B(BBK_DICT_SESSION(field_30c4))=0;
    B(BBK_DICT_SESSION(field_30c5))=0;
    W(BBK_DICT_SESSION(capacity))=3000;
    W(BBK_DICT_SESSION(field_3084))=0;
    B(BBK_DICT_SESSION(language))=input->mode;
    unsigned storage=(unsigned)input->storage;
    W(BBK_DICT_SESSION(storage))=storage;
    W(BBK_DICT_SESSION(text))=storage;
    W(BBK_DICT_SESSION(rows))=storage+0x55f0;
    W(BBK_DICT_SESSION(kinds))=storage+0x6d60;
    W(BBK_DICT_SESSION(request.kinds))=storage+0x6d60;
    W(BBK_DICT_SESSION(request.output))=(unsigned)input->cursor;
    W(BBK_DICT_SESSION(request.rows))=storage+0x55f0;
    W(BBK_DICT_SESSION(request.external_paths))=W(BBK_DICT_VIEW_SOURCE(external_paths));
    W(BBK_DICT_SESSION(request.query))=(unsigned)input->query;
    W(BBK_DICT_SESSION(request.search_rows))=W(BBK_DICT_ROWS_ADDR(search_row_count));
    H(BBK_DICT_SESSION(request.reload))=H((unsigned)input+offsetof(native_dictionary_search,active));
    native_gui_main_create create;
    native_dictionary_BuildSearchWindow(&create);
    create.callback=first ? native_dictionary_SearchViewProc : native_dictionary_SelectedSearchProc;
    create.caption=first ? BBK_DICT_SEARCH_ROM(caption) : BBK_DICT_SEARCH_ROM(results);
    run_window(&create);
    native_gui_EmptyMessages(parent);
    post_saved(parent,SEARCH_MSG);
    return (int)W(SEARCH_MSG);
}
DICT_FN(dictionary_query_RunSearchView)
int dictionary_query_RunSearchView(int parent,native_dictionary_search *state)
{
    return search_window(parent,state,1);
}
DICT_FN(native_dictionary_RunSelectedSearch)
int native_dictionary_RunSelectedSearch(int parent,native_dictionary_search *state)
{
    return search_window(parent,state,0);
}

static int show_selected_row(volatile native_dictionary_search *search)
{
    int status=(short)native_dictionary_RunDetail(W(BBK_DICT_ROWS_ADDR(row)),0);
    if(status==0x806)search->active=0;
    if(status==BBK_MSG_HOTKEY)return 1;
    if(DICT_MESSAGE.message==BBK_MSG_CHAR && DICT_MESSAGE.wp){
        DICT_SOURCE=native_dictionary_OpenSource((int)DICT_WINDOW,(const char *)BBK_DICT_VIEW_ADDR(current_path),DICT_KIND);
        native_dictionary_ReleaseView();
        if(native_dictionary_RunResults(H(BBK_DICT_EVENT_FIELD(wp)))==BBK_MSG_HOTKEY)return 1;
    }
    return 0;
}
DICT_FN(dictionary_query_RunSearchSelection)
int dictionary_query_RunSearchSelection(native_dictionary_search *search)
{
    for(;;){
        native_dictionary_SetContextText((const char *)BBK_DICT_CONFIG_ROM(help_results));
        native_dictionary_RunSelectedSearch((int)DICT_WINDOW,search);
        native_gui_GetMessage((native_message *)BBK_DICT_CURRENT_EVENT,DICT_WINDOW);
        int message=DICT_MESSAGE.message;
        if(message==BBK_MSG_HOTKEY)break;
        if(message==BBK_MSG_KEYDOWN){
            unsigned key=DICT_MESSAGE.wp;
            if(key==BBK_SCANCODE_ESCAPE)return -1;
            if(key==BBK_SCANCODE_ENTER && show_selected_row(search))break;
        }else if(message!=BBK_MSG_COMMAND)continue;
        /* After an Enter action the original falls through to the second
         * independent high-word test on the freshly changed message. */
        if(H(BBK_DICT_EVENT_WP_HIGH)==7 && show_selected_row(search))break;
    }
    volatile native_dictionary_search *owner=search;
    unsigned storage=(unsigned)owner->storage;
    if(storage){
        native_runtime_free(storage);
        owner->storage=0;
    }
    return BBK_MSG_HOTKEY;
}

DICT_FN(native_dictionary_BuildResultWindow)
void native_dictionary_BuildResultWindow(volatile native_gui_main_create *out)
{
    out->style=0x28000000;
    out->exstyle=0;
    out->caption=W(W(RESULT_VIEW));
    out->menu=0;out->icon=0;
    out->callback=native_dictionary_ResultViewProc;
    fullscreen(out);
}
DICT_FN(dictionary_query_SelectResult)
unsigned dictionary_query_SelectResult(int parent,native_dictionary_result_view *view)
{
    native_gui_main_create create;
    W(RESULT_VIEW)=(unsigned)view;
    native_dictionary_BuildResultWindow(&create);
    run_window(&create);
    native_gui_EmptyMessages(parent);
    post_saved(parent,RESULT_MSG);
    return W(BBK_DICT_LIST(rows)+4u*W(BBK_DICT_LIST(selected)));
}

DICT_FN(native_dictionary_BuildTextWindow)
void native_dictionary_BuildTextWindow(volatile native_gui_main_create *out)
{
    out->style=0x28080000;
    out->exstyle=0;
    unsigned p=W(TEXT_VIEW);
    out->caption=BBK_DICT_PAGE_AT(p,caption);
    out->menu=0;out->icon=0;
    out->callback=native_dictionary_TextViewProc;
    out->left=H(BBK_DICT_PAGE_AT(p,left));
    out->top=H(BBK_DICT_PAGE_AT(p,top));
    unsigned left=H(BBK_DICT_PAGE_AT(p,left));
    out->right=(int)(left+H(BBK_DICT_PAGE_AT(p,width)));
    if(B(BBK_DICT_MENU_ADDR(expanded))){
        int top=H(BBK_DICT_PAGE_AT(p,top));
        out->bottom=top+H(BBK_DICT_PAGE_AT(p,height));
    }else{
        p=W(TEXT_VIEW);
        int top=H(BBK_DICT_PAGE_AT(p,top));
        out->bottom=top+H(BBK_DICT_PAGE_AT(p,height))-21;
    }
    finish(out);
}
DICT_FN(native_dictionary_RunTextModal)
int native_dictionary_RunTextModal(int parent,volatile void *view)
{
    native_message msg;
    native_gui_main_create create;
    W(TEXT_VIEW)=(unsigned)view;
    native_dictionary_BuildTextWindow(&create);
    unsigned hwnd=native_gui_CreateMainWindow(&create);
    W(TEXT_WIN)=hwnd;
    unsigned dest=native_gui_GetWindowAdditionalData(hwnd);
    native_runtime_memcpy(dest,(unsigned)view,BBK_DICT_PAGE_SIZE);
    hwnd=W(TEXT_WIN);
    native_gui_SendMessage((int)hwnd,BBK_MSG_DV_SETTEXT,0,W(BBK_DICT_PAGE_AT((unsigned)view,text)));
    while(native_gui_GetMessage(&msg,W(TEXT_WIN))){
        native_gui_TranslateMessage(&msg);
        native_gui_DispatchMessage(&msg);
    }
    native_gui_MainWindowCleanup(W(TEXT_WIN));
    native_gui_EmptyMessages(parent);
    post_saved(parent,RESULT_MSG);
    if(!W(SNAPSHOT))return 1;
    if(W(RESULT_MSG)==BBK_MSG_KEYDOWN && W(BBK_DICT_MODAL(wp))-BBK_SCANCODE_CURSORBLOCKLEFT<=1u)return 1;
    native_dictionary_RestoreSnapshot(W(SNAPSHOT));
    if(W(RESULT_MSG)!=BBK_MSG_SETTING){
        native_runtime_free(W(SNAPSHOT));
        W(SNAPSHOT)=0;
    }
    return 1;
}

DICT_FN(native_dictionary_BuildViewerMenu)
void native_dictionary_BuildViewerMenu(volatile native_gui_main_create *out)
{
    descriptor(out,0x8100000,BBK_DICT_CONFIG_ROM(empty),native_dictionary_ViewerMenuProc);
    out->left=15;
    unsigned height=W(BBK_SCREEN_HEIGHT_ADDR);
    out->top=(int)(height-161u);
    out->right=57;out->bottom=(int)(height-21u);
    out->background=native_gui_GetSysPixelIndex(15);
    out->additional_data=0;out->host=DICT_WINDOW;
}
DICT_FN(native_dictionary_RunViewerMenu)
int native_dictionary_RunViewerMenu(int parent)
{
    (void)parent;
    native_gui_main_create create;
    native_dictionary_BuildViewerMenu(&create);
    run_window(&create);
    return 1;
}

DICT_FN(native_dictionary_BuildSourceMenu)
void native_dictionary_BuildSourceMenu(volatile native_gui_main_create *out)
{
    descriptor(out,0x8000000,BBK_DICT_CONFIG_ROM(empty),native_dictionary_SourceMenuProc);
    out->left=45;out->top=77;out->right=117;
    unsigned count=B(BBK_DICT_MENU_ADDR(count));
    out->bottom=count>4 ? 162 : count==1 ? 102 : 77+21*B(BBK_DICT_MENU_ADDR(count));
    finish(out);
}
DICT_FN(native_dictionary_RunSourceMenu)
int native_dictionary_RunSourceMenu(int parent)
{
    (void)parent;
    native_gui_main_create create;
    native_dictionary_BuildSourceMenu(&create);
    run_window(&create);
    return 1;
}

DICT_FN(native_dictionary_BuildCollectionMenu)
void native_dictionary_BuildCollectionMenu(volatile native_gui_main_create *out)
{
    descriptor(out,0x8000000,BBK_DICT_CONFIG_ROM(empty),native_dictionary_CollectionMenuProc);
    out->left=45;out->top=77;out->right=117;out->bottom=162;
    finish(out);
}
DICT_FN(native_dictionary_RunCollectionModal)
int native_dictionary_RunCollectionModal(int parent)
{
    unsigned rect[4];
    native_gui_main_create create;
    native_gui_GetClientRect((unsigned)parent,rect);
    native_dictionary_BuildCollectionMenu(&create);
    create.host=(unsigned)parent;
    create.left=(int)(rect[2]-rect[0]-72u)>>1;
    create.right=(int)(rect[2]-(unsigned)create.left);
    unsigned height=B(BBK_DICT_MENU_ADDR(count))>4 ? 85u : 21u*B(BBK_DICT_MENU_ADDR(count));
    create.top=(int)(rect[3]-rect[1]-height)>>1;
    if(B(BBK_DICT_MENU_ADDR(count))==1)create.bottom=(int)((unsigned)create.top+25u);
    else create.bottom=(int)(rect[3]-(unsigned)create.top);
    W(TEXT_VIEW)=native_gui_GetWindowAdditionalData((unsigned)parent);
    run_window(&create);
    post_saved(parent,RESULT_MSG);
    return 1;
}
