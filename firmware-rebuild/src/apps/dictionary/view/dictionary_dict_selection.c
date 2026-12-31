/* SPDX-License-Identifier: Apache-2.0
 * 0204b85a. Look up a selection using the installed dictionary sources.
 */
#include "native_dictionary_view_messages.h"
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_event_ram.h"
#include "native_dictionary_query_ram.h"
#include "native_dictionary_catalog_ram.h"
#include "native_dictionary_navigation_ram.h"
#include "native_dictionary_view_ram.h"
#include "native_dictionary_dictview.h"

enum {
    SOURCES=BBK_DICT_MENU_ADDR(installed), FAMILY_MAP=BBK_DICT_CONFIG_ROM(collection_flags), FIRST_LIST=BBK_DICT_MENU_ADDR(first_group),
    SECOND_LIST=BBK_DICT_MENU_ADDR(second_group), FIRST_COUNT=BBK_DICT_MENU_ADDR(first_count), SECOND_COUNT=BBK_DICT_MENU_ADDR(second_count),
    COUNT=BBK_DICT_MENU_ADDR(count), CHOICE=BBK_DICT_MENU_ADDR(choice), FAMILY=BBK_DICT_MENU_ADDR(family),
    RECORD=BBK_DICT_RECORD_SLOT(0), PATH=BBK_DICT_VIEW_ADDR(current_path), SOURCES_PATH=BBK_DICT_CATALOG_ADDR(source_paths),
    ROW=BBK_DICT_ROWS_ADDR(row), ROWS=BBK_DICT_ROWS_ADDR(entry_count)
};

static void message(int parent,unsigned text)
{
    native_gui_MessageBox(parent,(const signed char *)text,(const signed char *)BBK_DICT_CONFIG_ROM(prompt_title),0x100000);
}

static void close_result(void)
{
    native_dictionary_ReleaseView();
    native_dictionary_ReleaseBuffers();
    native_dictionary_Cleanup(0);
}

/* The data slots at 02000bc4 and 0220ffe0 can supply this entry directly.
 * Families 1 and 2 select an index. Other values keep R1 if a prior COUNT
 * remains nonzero. Copy R1 into the final argument before the C body.
 * The C DictView callers supply the saved value directly to the body. */
/* No CALL or stack adjustment. Both linker scripts require the body
 * to begin immediately after the final register move. */
__attribute__((used,naked,section(".c_native_dictionary_OpenDictSelection")))
int native_dictionary_OpenDictSelection(int parent,const char *text,unsigned family)
{
    __asm__ volatile("ld.w %r9, %r1\n");
}

__attribute__((used,noinline,section(".c_body_native_dictionary_OpenDictSelection")))
int native_dictionary_OpenDictSelection_body(int parent,const char *text,unsigned family,
                                               unsigned initial_saved_kind)
{
    TV_B(FAMILY)=(unsigned char)family;
    TV_B(SECOND_COUNT)=0;
    TV_B(FIRST_COUNT)=0;
    for(unsigned i=0;i<BBK_BUILTIN_DICT_COUNT;++i){
        if(!(TV_W(SOURCES)&(1u<<i)))continue;
        if(TV_B(FAMILY_MAP+i)){
            TV_B(SECOND_LIST+TV_B(SECOND_COUNT))=(unsigned char)i;
            ++TV_B(SECOND_COUNT);
        }else{
            TV_B(FIRST_LIST+TV_B(FIRST_COUNT))=(unsigned char)i;
            ++TV_B(FIRST_COUNT);
        }
    }
    if(TV_B(FAMILY)==1)TV_B(COUNT)=TV_B(FIRST_COUNT);
    if(TV_B(FAMILY)==2)TV_B(COUNT)=TV_B(SECOND_COUNT);
    if(!TV_B(COUNT)){
        if(TV_B(FAMILY)==1){
            native_gui_InvalidateRect(parent,0,1);
            message(parent,BBK_DICT_ERRORS_ROM(no_english_source));
        }
        if(TV_B(FAMILY)==2){
            native_gui_InvalidateRect(parent,0,1);
            message(parent,BBK_DICT_ERRORS_ROM(no_chinese_source));
        }
        return 0;
    }
    native_dictionary_RunCollectionModal(parent);
    if(TV_W(BBK_DICT_MODAL(message))==BBK_MSG_KEYUP && TV_W(BBK_DICT_MODAL(wp))==BBK_SCANCODE_ESCAPE){
        native_gui_InvalidateRect(parent,0,1);
        TV_W(BBK_DICT_MODAL(message))=0;
        TV_W(BBK_DICT_MODAL(wp))=0;
        return 0;
    }
    unsigned kind=initial_saved_kind;
    if(TV_B(FAMILY)==1)kind=TV_B(FIRST_LIST+TV_B(CHOICE));
    if(TV_B(FAMILY)==2)kind=TV_B(SECOND_LIST+TV_B(CHOICE));
    native_gui_InvalidateRect(parent,0,1);
    native_dictionary_CaptureViewerRecord((volatile native_dictionary_viewer_record *)RECORD,
                                            (const char *)PATH,TV_W(ROW),DICT_KIND);
    int row=-1;
    if(*text){
        row=native_dictionary_FindCollectionRow(kind,text);
        if(row==-1 && TV_B(FAMILY)==1)row=native_dictionary_FindInflectedRow(kind,text);
    }
    if(row==-1){
        /* 0204ba5a uses an implicit caller-stack record. Use the existing
         * typed migration for that exact 548-byte copy, including its gaps. */
        native_dictionary_viewer_record saved;
        native_runtime_memcpy((unsigned)&saved,RECORD,sizeof saved);
        native_dictionary_RestoreViewerRecord(&saved);
        native_dictionary_ReleaseView();
        native_dictionary_ReleaseBuffers();
        message(parent,BBK_DICT_ERRORS_ROM(no_match));
        return 0;
    }
    int visible=(short)native_launcher_shell_visible();
    if(!visible)native_launcher_visibility(1,0);
    TV_W(ROWS)=native_dictionary_SourceCount(DICT_KIND);
    native_gui_main_create create;
    native_dictionary_BuildWindow(&create);
    DICT_WINDOW=native_gui_CreateMainWindow(&create);
    if(DICT_WINDOW==~0u)return 0;
    native_gui_ShowWindow(DICT_WINDOW,1);
    DICT_DC=(unsigned)native_gui_GetClientDC(DICT_WINDOW);
    if(DICT_FONT){
        native_gui_DestroyLogFont((struct T_GUI_LogFont *)DICT_FONT);
        DICT_FONT=0;
    }
    DICT_FONT=(unsigned)native_gui_SetHdcFont((int)DICT_DC,0);
    native_dictionary_Reset();
    native_runtime_strcpy(PATH,TV_W(SOURCES_PATH+4*DICT_KIND));
    int status=(unsigned short)native_dictionary_RunDetail((unsigned)row,2);
    if(status==0x806){
        if(TV_W(BBK_DICT_EVENT_FIELD(message))==17){
            unsigned character=TV_H(BBK_DICT_EVENT_FIELD(wp));
            TV_B(BBK_DICT_RESULT_FIELD(flag117))=1;
            unsigned lang=native_dictionary_ClassifyPath((const char *)PATH,DICT_KIND);
            TV_B(TV_LANGUAGE)=(unsigned char)lang;
            DICT_SOURCE=(unsigned char)lang;
            if(DICT_KIND<=9)TV_H(BBK_DICT_RESULT_FIELD(source114))=TV_B(TV_LANGUAGE);
            if(native_dictionary_RunResults((int)character)==BBK_MSG_HOTKEY)status=BBK_MSG_HOTKEY;
        }
        if(status!=BBK_MSG_HOTKEY)close_result();
    }
    if(status==BBK_MSG_HOTKEY){
        close_result();
        native_gui_PostMessage(parent,BBK_MSG_HOTKEY,0,0);
        return BBK_MSG_HOTKEY;
    }
    if(!visible)native_launcher_visibility(0,0);
    return 1;
}
