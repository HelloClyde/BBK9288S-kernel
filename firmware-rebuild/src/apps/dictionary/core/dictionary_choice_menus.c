/* SPDX-License-Identifier: Apache-2.0
 * 0204ae92 and 0204b3ee. Both dialogs use the same two source lists,
 * distinct control IDs, and separate client rectangles. Only the collection
 * menu owns a pointer capture. The source menu records a cancellation byte.
 */
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_interaction_ram.h"
#include "native_dictionary_page_ram.h"
#include "native_dictionary_panel_ram.h"
#include "native_dictionary_catalog_ram.h"
#include "native_dictionary_query_controllers.h"
#include "native_gui_fillbox.h"

#define W(a) DICT_WORD(a)
#define B(a) DICT_BYTE(a)
#include "native_gui_window_lifecycle_api.h"

static int populate(unsigned control,unsigned family)
{
    unsigned count,rows;
    if(family==1){count=BBK_DICT_MENU_ADDR(first_count);rows=BBK_DICT_MENU_ADDR(first_group);}
    else if(family==2){count=BBK_DICT_MENU_ADDR(second_count);rows=BBK_DICT_MENU_ADDR(second_group);}
    else return 0;
    for(unsigned i=0;i<B(count);++i){
        unsigned kind=B(rows+i);
        int list=(int)W(control);
        native_gui_SendMessage(list,0xf180,0,W(BBK_DICT_NAMES_RAM(source_labels)+4u*kind));
    }
    native_gui_SendMessage((int)W(control),0xf19e,0,0);
    native_gui_SetFocus(W(control));
    return 1;
}

static void paint_shadow(unsigned window,unsigned client)
{
    volatile DC *dc=native_gui_BeginPaint(window);
    unsigned old=native_gui_SetBrushColor((unsigned)dc,native_gui_GetSysPixelIndex(16));
    unsigned right=W(client+8);
    unsigned top=W(client+4);
    unsigned bottom=W(client+12);
    native_gui_FillBox((int)dc,(int)(right-2),(int)(top+2),3,(int)(bottom-2));
    unsigned left=W(client);
    bottom=W(client+12);
    right=W(client+8);
    native_gui_FillBox((int)dc,(int)(left+2),(int)(bottom-2),(int)(right-1),3);
    native_gui_SetBrushColor((unsigned)dc,old);
    native_gui_EndPaint(window,dc);
}

static int handle_choice(int window,int message,unsigned wp,unsigned lp,int collection)
{
    unsigned control=collection ? BBK_DICT_COLLECTION_CONTROL : BBK_DICT_SOURCE_CONTROL;
    unsigned client=control+__builtin_offsetof(struct NativeDictionaryChoiceControl,client);
    unsigned id=collection ? 0xb4 : 0xaa;
    switch(message){
    case 0x60:{
        if(!collection)native_gui_GetClientRect((unsigned)window,(unsigned *)client);
        W(BBK_DICT_MODAL(message))=0;W(BBK_DICT_MODAL(wp))=0;W(BBK_DICT_MODAL(lp))=0;
        if(collection)native_gui_GetClientRect((unsigned)window,(unsigned *)client);
        int left=(int)W(client);
        int top=(int)W(client+4);
        int width=(int)(W(client+8)-2);
        int height=(int)(W(client+12)-2);
        W(control)=native_gui_CreateWindowEx(BBK_DICT_ERRORS_ROM(list_class),BBK_DICT_CONFIG_ROM(empty),0x8100001,0,
                                             id,left,top,width,height,(unsigned)window,0);
        if(!populate(control,B(collection?BBK_DICT_MENU_ADDR(family):BBK_DICT_PAGE(family))))return 0;
        break;
    }
    case 0xb1:paint_shadow((unsigned)window,client);break;
    case 1:
        if(collection){
            native_gui_SetCapture((unsigned)window);
            B(BBK_DICT_MENU_ADDR(menu_pending))=1;
        }
        break;
    case 2:
        if(collection){
            native_gui_ReleaseCapture();
            B(BBK_DICT_MENU_ADDR(menu_pending))=0;
        }
        break;
    case 0x31:
        if(!collection)B(BBK_DICT_TEXT_RAM(skip_paint))=1;
        W(BBK_DICT_MODAL(message))=0x12;
        W(BBK_DICT_MODAL(wp))=1;
        native_gui_SendMessage(window,0x66,0,0);
        break;
    case 0x10:
        if((unsigned short)wp==1){
            if(!collection)B(BBK_DICT_TEXT_RAM(skip_paint))=1;
            W(BBK_DICT_MODAL(message))=0x12;
            W(BBK_DICT_MODAL(wp))=wp;
            W(BBK_DICT_MODAL(lp))=lp;
            native_gui_PostMessage(window,0x66,0,0);
        }else if((unsigned short)wp==28)goto selected;
        break;
    case 0x120:
        if((unsigned short)wp!=id || wp>>16!=7)break;
    selected:
        B(BBK_DICT_MENU_ADDR(choice))=(unsigned char)native_gui_SendMessage((int)W(control),0xf19f,0,0);
        native_gui_PostMessage(window,0x66,0,0);
        break;
    case 0x66:
        if(collection && B(BBK_DICT_MENU_ADDR(menu_pending))){
            native_gui_ReleaseCapture();
            B(BBK_DICT_MENU_ADDR(menu_pending))=0;
        }
        native_gui_DestroyControl(W(control));
        native_gui_DestroyMainWindow((unsigned)window);
        native_gui_PostQuitMessage((unsigned)window);
        return 0;
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}

DICT_FN(native_dictionary_SourceMenuProc)
int native_dictionary_SourceMenuProc(int window,int message,unsigned wp,unsigned lp)
{
    return handle_choice(window,message,wp,lp,0);
}
DICT_FN(native_dictionary_CollectionMenuProc)
int native_dictionary_CollectionMenuProc(int window,int message,unsigned wp,unsigned lp)
{
    return handle_choice(window,message,wp,lp,1);
}

__attribute__((used,aligned(4),section(".bss.native_dictionary_catalog")))
__typeof__(native_dictionary_catalog) native_dictionary_catalog;
_Static_assert(sizeof(native_dictionary_catalog)==92,"native_dictionary_catalog extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_menu")))
__typeof__(native_dictionary_menu) native_dictionary_menu;
_Static_assert(sizeof(native_dictionary_menu)==80,"native_dictionary_menu extent");

__attribute__((used,aligned(4),section(".bss.native_dictionary_header_names")))
__typeof__(native_dictionary_header_names) native_dictionary_header_names;
_Static_assert(sizeof(native_dictionary_header_names)==48,"native_dictionary_header_names extent");
