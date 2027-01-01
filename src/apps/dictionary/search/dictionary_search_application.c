#include "native_dictionary_labels_rom.h"
#include "native_dictionary_event_ram.h"
#include "native_dictionary_page_ram.h"
#include "native_dictionary_query_controllers.h"
#include "native_dictionary_source_selector.h"

DICT_FN(native_dictionary_SearchMain)
int native_dictionary_SearchMain(void)
{
    char query[120],text[520];
    native_dictionary_search search;
    native_gui_main_create create;
    (void)native_runtime_memset((unsigned)query,0,120);
    native_dictionary_BuildWindow(&create);
    DICT_WINDOW=native_gui_CreateMainWindow(&create);
    if(DICT_WINDOW==~0u)return 0;
    (void)native_gui_ShowWindow(DICT_WINDOW,1);
    DICT_DC=(unsigned)native_gui_GetClientDC(DICT_WINDOW);
    native_dictionary_Reset();
    search.query=query;search.mode=2;search.text=text;
    search.storage=(void *)native_runtime_malloc(30000);
    search.cursor=search.storage;search.active=1;
    search.flags=0;search.window=(int)DICT_WINDOW;
    (void)native_dictionary_SearchInitialize();
    for(;;){
        (void)native_runtime_memset((unsigned)query,0,120);
        native_dictionary_SetContextText((const char *)BBK_DICT_CONFIG_ROM(help_image));
        (void)native_dictionary_SelectSource((int)DICT_WINDOW,DICT_SOURCE);
        (void)native_gui_GetMessage((native_message *)BBK_DICT_CURRENT_EVENT,DICT_WINDOW);
        unsigned message=(unsigned)DICT_MESSAGE.message;
        if(message==0x7fe){
            (void)native_dictionary_ReleaseBuffers();
            native_dictionary_ReleaseView();
            if(search.storage){native_runtime_free((unsigned)search.storage);search.storage=0;}
            native_dictionary_Cleanup(0);return 0x7fe;
        }
        if(message==0x806){
            native_dictionary_ReleaseView();
            (void)native_dictionary_ReleaseBuffers();
            native_dictionary_Cleanup(0);
            if(search.storage){native_runtime_free((unsigned)search.storage);search.storage=0;}
            return 1;
        }
        if(message==1){
            native_gui_rectangle close;
            native_gui_SetRect(&close,145,1,158,13);
            if(native_gui_PtInRect(&close,(short)DICT_MESSAGE.lp,(short)(DICT_MESSAGE.lp>>16))){
                native_dictionary_ReleaseView();
                (void)native_dictionary_ReleaseBuffers();
                if(search.storage){native_runtime_free((unsigned)search.storage);search.storage=0;}
                native_dictionary_Cleanup(0);return 1;
            }
        }else if(message!=0x10||DICT_MESSAGE.wp!=28)continue;
        if(native_dictionary_SearchResults(&search)==0x7fe){
            (void)native_dictionary_ReleaseBuffers();
            native_dictionary_ReleaseView();
            if(search.storage){native_runtime_free((unsigned)search.storage);search.storage=0;}
            native_dictionary_Cleanup(0);return 0x7fe;
        }
    }
}

DICT_FN(native_search_engine)
int native_search_engine(int parent)
{(void)parent;DICT_BYTE(BBK_DICT_VIEW_SOURCE(requested_kind))=10;return native_dictionary_SearchMain();}

#define DICTIONARY_APP(n,k) \
 DICT_FN(n) int n(int parent){ \
 (void)parent;DICT_BYTE(BBK_DICT_VIEW_SOURCE(requested_kind))=(k); \
 return native_dictionary_Run((unsigned char)(k),(const char *)BBK_DICT_CONFIG_ROM(empty)); }
DICTIONARY_APP(native_longman_contemporary,0)
DICTIONARY_APP(native_longman_bilingual,1)
DICTIONARY_APP(native_longman_100k,2)
DICTIONARY_APP(native_new_english_chinese,3)
DICTIONARY_APP(native_modern_chinese,4)
DICTIONARY_APP(native_idiom_dictionary,5)
DICTIONARY_APP(native_phrase_dictionary,6)
DICTIONARY_APP(native_new_words,7)
DICTIONARY_APP(native_modern_chinese_english,8)
DICTIONARY_APP(native_classical_chinese,9)
