/* SPDX-License-Identifier: Apache-2.0 */
/* Original310 instruction action consumer. The original9304 implicit caller
 * stack operation is represented by an explicit typed record, not wrapped. */
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_event_ram.h"
#include "native_dictionary_page_ram.h"
#include "native_dictionary_panel_ram.h"
#include "native_dictionary_catalog_ram.h"
#include "native_dictionary_navigation_ram.h"
#include "native_dictionary_view_ram.h"
#include "native_dictionary_viewer.h"
#include "native_gui_system_actions.h"
#include "native_gui_messagebox_api.h"
void native_launcher_visibility(unsigned,unsigned);
#define VIEWER_FN(n) __attribute__((noinline,used,section(".c_" #n)))
#define W(a) (*(volatile unsigned *)(a))
#define H(a) (*(volatile unsigned short *)(a))
#define B(a) (*(volatile unsigned char *)(a))
#define MSG (*(volatile native_message *)BBK_DICT_CURRENT_EVENT)
typedef struct {
    native_dictionary_viewer_record record;
    char selected[120];
    char path[520];
} viewer_action_frame;
_Static_assert(sizeof(viewer_action_frame)==1188&&
 __builtin_offsetof(viewer_action_frame,selected)==548&&
 __builtin_offsetof(viewer_action_frame,path)==668,"actual local1188, incoming fifth argument at1208 after frame/save/return");
static __attribute__((always_inline)) inline void copy_selected(char *out)
{
    unsigned source=W(BBK_DICT_PAGE(selected));
    if(B(source)==13u){
        unsigned length=W(BBK_DICT_PAGE(selected_bytes));
        if(length){(void)native_runtime_memcpy((unsigned)out,source+1u,length-1u);return;}
    }
    source=W(BBK_DICT_PAGE(selected));
    unsigned length=W(BBK_DICT_PAGE(selected_bytes));
    (void)native_runtime_memcpy((unsigned)out,source,length);
}
static __attribute__((always_inline)) inline void preserve_selected_state(void)
{
    (void)native_dictionary_CaptureViewerRecord((volatile native_dictionary_viewer_record *)BBK_DICT_RECORD_SLOT(1),
      (const char *)BBK_DICT_VIEW_ADDR(current_path),W(BBK_DICT_ROWS_ADDR(row)),B(BBK_DICT_VIEW_ADDR(kind)));
}
static __attribute__((always_inline)) inline void selected_error(void)
{
    B(BBK_DICT_TEXT_RAM(skip_paint))=1;
    (void)native_gui_MessageBox(0,(const signed char *)BBK_DICT_ERRORS_ROM(no_match),(const signed char *)BBK_DICT_CONFIG_ROM(prompt_title),0x100000);
}
static __attribute__((always_inline)) inline void restore_selected(viewer_action_frame *f)
{
    (void)native_runtime_memcpy((unsigned)&f->record,BBK_DICT_RECORD_SLOT(1),sizeof f->record);
    (void)native_dictionary_RestoreViewerRecord(&f->record);
}
static __attribute__((always_inline)) inline void map_category_action(void)
{
    unsigned index=(B(W(BBK_DICT_PAGE(selected))+1u)&7u)-1u;
    MSG.wp=B(BBK_DICT_CONFIG_ROM(key_codes)+index);
}

VIEWER_FN(native_dictionary_ProcessTextActions)
int native_dictionary_ProcessTextActions(unsigned row,unsigned unused7,unsigned unused8,unsigned raw_action,unsigned raw_related)
{
    (void)unused7;(void)unused8;
    viewer_action_frame f;
    unsigned action=(unsigned char)raw_action,related=(unsigned char)raw_related,handled=0;
    (void)native_runtime_memset((unsigned)f.selected,0,120);
    (void)native_runtime_memset((unsigned)f.path,0,520);
    (void)native_gui_GetMessage((native_message *)BBK_DICT_CURRENT_EVENT,W(BBK_DICT_NAV_ADDR(ui.window)));
    switch(MSG.message){
    case 0x806:
        handled=1; /* Original8FB4 is the JRNE.D delay for BOTH outcomes. */
        if(related==1u)MSG.message=0x800;
        break;
    case 0x7fc:{
        related=B(BBK_DICT_VIEW_ADDR(kind));
        unsigned previous_row=W(BBK_DICT_ROWS_ADDR(row));
        action=B(BBK_DICT_VIEW_ADDR(language));
        if((unsigned char)native_dictionary_ChooseViewerAction(row)==0){
            B(BBK_DICT_VIEW_ADDR(kind))=(unsigned char)related;W(BBK_DICT_ROWS_ADDR(row))=previous_row;
            B(BBK_DICT_VIEW_ADDR(language))=(unsigned char)action;break;
        }
        handled=1;
        int chosen_message=MSG.message;
        if(chosen_message==0x803||chosen_message==0x801||chosen_message==0x11||chosen_message==0x7fe)break;
        unsigned menu=(unsigned)B(BBK_DICT_MENU_ADDR(action))-1u;
        if(menu<=4u){MSG.message=0x7fc;MSG.wp=0;MSG.lp=0;}
        else{MSG.message=0x801;MSG.wp=0x7fc;MSG.lp=0;}
        break;
    }
    case 0x7fa:
        B(BBK_DICT_MENU_ADDR(show_pronunciation))=1;
        native_dictionary_PlayPronunciation(B(BBK_DICT_VIEW_ADDR(kind)),row);
        B(BBK_DICT_MENU_ADDR(show_pronunciation))=0;
        break;
    case 1:
        if((unsigned)(B(BBK_DICT_PAGE(family))-1u)<=1u){
            copy_selected(f.selected);preserve_selected_state();(void)native_gui_SaveScreen();
            W(BBK_DICT_ROWS_ADDR(row))=native_dictionary_ProcessSelectedTextWithState(f.selected,(unsigned char)(B(BBK_DICT_PAGE(family))-1u),action);
            (void)native_gui_RestoreScreen();
            unsigned selected=W(BBK_DICT_ROWS_ADDR(row));
            if(selected==~0u){selected_error();restore_selected(&f);break;}
            if(selected==~1u){restore_selected(&f);break;}
            MSG.message=0x801;MSG.wp=2;MSG.lp=0;handled=1;
            if(related==1u){W(BBK_DICT_PAGE(selected_bytes))=0;H(BBK_DICT_PAGE(first_line))=0;}
        }
        if(B(BBK_DICT_PAGE(family))==3u){map_category_action();handled=1;}
        break;
    case 0x11:
        MSG.message=0x11;B(BBK_DICT_NAV_ADDR(level))=0;handled=1;break;
    case 0x10:{
        unsigned key=MSG.wp; /* Original91B6 single word supplies both tests. */
        if(key==1u){
            unsigned expanded=B(BBK_DICT_MENU_ADDR(expanded));
            if(expanded==1u){
                B(BBK_DICT_MENU_ADDR(expanded))=0;B(BBK_DICT_PAGE(selection_enabled))=(unsigned char)expanded;
                native_dictionary_SetDesktopLayout(0);native_launcher_visibility(expanded,expanded);
                MSG.message=0x800;handled=expanded;
            }else{
                if(related==1u){
                    if(B(BBK_DICT_VIEW_ADDR(category))==1u)B(BBK_DICT_MENU_ADDR(related))=(unsigned char)related;
                    MSG.message=0x800;
                }else MSG.message=0x806;
                handled=1;
            }
        }else if(key==0x1cu&&action){
            if((unsigned)(B(BBK_DICT_PAGE(family))-1u)<=1u){
                copy_selected(f.selected);preserve_selected_state();(void)native_gui_SaveScreen();
                W(BBK_DICT_ROWS_ADDR(row))=native_dictionary_ProcessSelectedTextWithState(f.selected,(unsigned char)(B(BBK_DICT_PAGE(family))-1u),action);
                (void)native_gui_RestoreScreen();
                unsigned selected=W(BBK_DICT_ROWS_ADDR(row));
                if(selected==~0u){selected_error();restore_selected(&f);break;}
                if(selected==~1u){restore_selected(&f);break;}
                MSG.message=0x801;MSG.wp=0x12;MSG.lp=0x1c;handled=1;
                if(related==1u){W(BBK_DICT_PAGE(selected_bytes))=0;H(BBK_DICT_PAGE(first_line))=0;}
            }
            if(B(BBK_DICT_PAGE(family))==3u){map_category_action();handled=1;}
        }else{
            key=MSG.wp; /* Original935C performs a separate fallback reload. */
            if(key-0x69u<=1u&&related==0u){MSG.message=0x801;MSG.lp=key;MSG.wp=0x12;handled=1;}
        }
        break;}
    case 0x7fe:handled=1;break;
    default:break;
    }
    if(handled==1u){
        (void)native_gui_EmptyMessages((int)W(BBK_DICT_NAV_ADDR(ui.window)));
        (void)native_gui_PostMessage((int)W(BBK_DICT_NAV_ADDR(ui.window)),MSG.message,MSG.wp,MSG.lp);
    }
    return (int)handled;
}
