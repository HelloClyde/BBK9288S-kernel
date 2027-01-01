/* SPDX-License-Identifier: Apache-2.0
 * Viewer action menu, selected text and inflection fallback. The two
 * original calls into 0204b23a pass R2 implicitly. Both now pass the
 * original action explicitly, with no change to the numeric entry ABI.
 */
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_query_ram.h"
#include "native_dictionary_interaction_ram.h"
#include "native_dictionary_page_ram.h"
#include "native_dictionary_panel_ram.h"
#include "native_dictionary_catalog_ram.h"
#include "native_dictionary_view_ram.h"
#include "native_dictionary_viewer.h"
#include "native_dictionary_configure.h"
#include "native_dictionary_services.h"
#define W(a) DICT_WORD(a)
#define B(a) DICT_BYTE(a)
#define RECORD ((native_dictionary_source_record *)BBK_DICT_ACTIVE_RECORD)
enum { COUNT_FIRST=BBK_DICT_MENU_ADDR(first_count), COUNT_SECOND=BBK_DICT_MENU_ADDR(second_count), COUNT=BBK_DICT_MENU_ADDR(count),
       SELECTED=BBK_DICT_MENU_ADDR(choice), FAMILY=BBK_DICT_PAGE(family), ACTION=BBK_DICT_MENU_ADDR(action) };
int native_dictionary_RunSourceMenu(int);
int native_dictionary_RunViewerMenu(int);
int native_dictionary_SearchWord(const char *);
unsigned native_dictionary_StoreViewerWord(int,unsigned,unsigned);
static inline void notify(unsigned text)
{
    native_gui_MessageBox(0,(const signed char *)text,(const signed char *)BBK_DICT_CONFIG_ROM(prompt_title),0x100000);
}
static inline void save_source(void)
{
    B(BBK_DICT_VIEW_ADDR(previous_kind))=DICT_KIND;
    native_runtime_strcpy(BBK_DICT_VIEW_ADDR(collection_path),BBK_DICT_VIEW_ADDR(current_path));
}

DICT_FN(native_dictionary_ChooseViewerAction)
unsigned native_dictionary_ChooseViewerAction(unsigned row)
{
    W(BBK_DICT_ROWS_ADDR(row))=row;
    native_dictionary_RunViewerMenu((int)DICT_WINDOW);
    unsigned snapshot=W(BBK_DICT_TEXT_RAM(snapshot));
    if(snapshot){
        native_dictionary_RestoreSnapshot(snapshot);
        native_runtime_free(W(BBK_DICT_TEXT_RAM(snapshot)));
        W(BBK_DICT_TEXT_RAM(snapshot))=0;
    }
    unsigned item=B(ACTION);
    if(item==7){
        if(B(BBK_DICT_MENU_ADDR(missing)))notify(BBK_DICT_ERRORS_ROM(font_missing));
        else{
            unsigned char next=(unsigned char)(B(BBK_DICT_TEXT_RAM(face))+1u);
            B(BBK_DICT_TEXT_RAM(face))=next;
            B(BBK_DICT_TEXT_RAM(face))=(unsigned char)native_runtime_unsigned_remainder(next,3);
        }
        save_source();
        return 0;
    }
    if(item==6){
        if(DICT_KIND>9)return 0;
        save_source();
        int parent=(int)DICT_WINDOW;
        unsigned kind=DICT_KIND;
        native_dictionary_StoreViewerWord(parent,kind,W(BBK_DICT_ROWS_ADDR(row)));
        return 0;
    }
    item=B(ACTION);
    unsigned category;
    if(item==5){
        if(B(BBK_DICT_MENU_ADDR(enabled[3]))!=1)return 0;
        category=4;
    }else if(item==4){
        if(B(BBK_DICT_MENU_ADDR(enabled[2]))!=1)return 0;
        category=9;
    }else if(B(ACTION)==3){
        if(B(BBK_DICT_MENU_ADDR(enabled[1]))!=1)return 0;
        category=3;
    }else{
        item=B(ACTION);
        if(item==2){
            if(B(BBK_DICT_MENU_ADDR(enabled))!=1)return 0;
            category=1;
        }else{
            if(item!=1 || B(BBK_DICT_MENU_ADDR(enabled[4]))!=1)return 0;
            category=7;
        }
    }
    if(DICT_KIND>9)return 0;
    B(BBK_DICT_VIEW_ADDR(category))=(unsigned char)category;
    return 1;
}

static unsigned choose(unsigned raw_kind)
{
    unsigned kind=(unsigned char)raw_kind;
    unsigned slot=BBK_DICT_CATALOG_ADDR(source_paths)+4u*kind;
    native_runtime_strcpy(BBK_DICT_VIEW_ADDR(collection_path),W(slot));
    native_runtime_strcpy(BBK_DICT_VIEW_ADDR(current_path),W(slot));
    B(BBK_DICT_VIEW_ADDR(previous_kind))=(unsigned char)kind;
    DICT_KIND=(unsigned char)kind;
    return slot;
}

DICT_FN(native_dictionary_FindCollectionRow)
int native_dictionary_FindCollectionRow(unsigned kind,const char *query)
{
    unsigned slot=choose(kind);
    int result=-1;
    if((unsigned char)native_dictionary_LoadConfiguration((const char *)W(slot),RECORD,0)){
        native_dictionary_ActivateSource(RECORD);
        result=native_dictionary_SearchWord(query);
        native_dictionary_ReleaseView();
    }
    native_dictionary_ReleaseBuffers();
    return result;
}

static inline int try_suffix(char *scratch,const char *query,unsigned length,unsigned char ending)
{
    unsigned end=(unsigned)query+length;
    if(B(end-1)!=ending)return -1;
    native_runtime_strncpy((unsigned)scratch,(unsigned)query,length-1);
    int result=native_dictionary_SearchWord(scratch);
    if(result==-1 && B(end-2)=='e' && B(end-1)==ending){
        native_runtime_memset((unsigned)scratch,0,500);
        native_runtime_strncpy((unsigned)scratch,(unsigned)query,length-2);
        result=native_dictionary_SearchWord(scratch);
    }
    return result;
}

/* Original 0204bcee checks backward from the terminator without a length
 * guard. Short or oversized strings are an unsafe native domain. */
DICT_FN(native_dictionary_FindInflectedRow)
int native_dictionary_FindInflectedRow(unsigned kind,const char *query)
{
    char scratch[500];
    native_runtime_memset((unsigned)scratch,0,500);
    unsigned slot=choose(kind);
    unsigned length=native_runtime_strlen((unsigned)query);
    int result=-1;
    if((unsigned char)native_dictionary_LoadConfiguration((const char *)W(slot),RECORD,0)){
        native_dictionary_ActivateSource(RECORD);
        result=try_suffix(scratch,query,length,'s');
        if(result==-1)result=try_suffix(scratch,query,length,'d');
        unsigned end=(unsigned)query+length;
        if(result==-1 && B(end-3)=='i' && B(end-2)=='n' && B(end-1)=='g'){
            native_runtime_strncpy((unsigned)scratch,(unsigned)query,length-3);
            result=native_dictionary_SearchWord(scratch);
        }
        native_dictionary_ReleaseView();
    }
    native_dictionary_ReleaseBuffers();
    return result;
}

/* External callers of the original entry carry a live value in R2.
 * Transfer it as an ordinary final parameter before using the stack.
 * Recovered callers already pass this value directly to WithState. */
/* No CALL or stack adjustment. Both linker scripts require the body
 * to begin immediately after the final register move. */
__attribute__((used,naked,section(".c_native_dictionary_ProcessSelectedText")))
unsigned native_dictionary_ProcessSelectedText(const char *query,unsigned raw_index)
{
    __asm__ volatile("ld.w %r8, %r2\n");
}

__attribute__((used,noinline,section(".c_body_native_dictionary_ProcessSelectedText")))
unsigned native_dictionary_ProcessSelectedTextWithState(const char *query,unsigned raw_index,
                                                        unsigned initial_saved_kind)
{
    unsigned index=(unsigned char)raw_index;
    B(COUNT_SECOND)=0;
    B(COUNT_FIRST)=0;
    if(B(FAMILY)==1 && !index && B((unsigned)query)>0x80){
        B(FAMILY)=2;
        index=1;
    }
    for(unsigned kind=0;kind<=9;++kind){
        if(!(W(BBK_DICT_MENU_ADDR(installed))&(1u<<kind)))continue;
        if(B(BBK_DICT_CONFIG_ROM(collection_flags)+kind)){
            B(BBK_DICT_MENU_ADDR(second_group)+B(COUNT_SECOND))=(unsigned char)kind;
            B(COUNT_SECOND)=(unsigned char)(B(COUNT_SECOND)+1u);
        }else{
            B(BBK_DICT_MENU_ADDR(first_group)+B(COUNT_FIRST))=(unsigned char)kind;
            B(COUNT_FIRST)=(unsigned char)(B(COUNT_FIRST)+1u);
        }
    }
    unsigned family=B(FAMILY);
    if(family==1){
        B(COUNT)=B(COUNT_FIRST);
        family=B(FAMILY);
    }
    if(family==2)B(COUNT)=B(COUNT_SECOND);
    if(!B(COUNT)){
        family=B(FAMILY);
        if(family==1){notify(BBK_DICT_ERRORS_ROM(no_english_source));family=B(FAMILY);}
        if(family==2)notify(BBK_DICT_ERRORS_ROM(no_chinese_source));
        return ~1u;
    }
    native_dictionary_RunSourceMenu((int)DICT_WINDOW);
    unsigned kind=initial_saved_kind;
    if(index==0)kind=B(BBK_DICT_MENU_ADDR(first_group)+B(SELECTED));
    if(index==1)kind=B(BBK_DICT_MENU_ADDR(second_group)+B(SELECTED));
    if(W(BBK_DICT_MODAL(message))==0x12 && W(BBK_DICT_MODAL(wp))==1)return ~1u;
    if(!B((unsigned)query))return ~0u;
    int result=native_dictionary_FindCollectionRow(kind,query);
    if(result==-1 && B(FAMILY)==1)result=native_dictionary_FindInflectedRow(kind,query);
    return (unsigned)result;
}
