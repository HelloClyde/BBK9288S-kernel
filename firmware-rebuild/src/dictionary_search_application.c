#include "native_dictionary_apps.h"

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
    dictionary_backend_Reset();
    search.query=query;search.mode=2;search.text=text;
    search.storage=(void *)native_runtime_malloc(30000);
    search.cursor=search.storage;search.active=1;
    search.flags=0;search.window=(int)DICT_WINDOW;
    (void)dictionary_backend_SearchInitialize();
    for(;;){
        (void)native_runtime_memset((unsigned)query,0,120);
        native_dictionary_SetContextText((const char *)0x2205838u);
        (void)dictionary_backend_SelectSource((int)DICT_WINDOW,DICT_SOURCE);
        (void)native_gui_GetMessage((native_message *)0x22f5c0cu,DICT_WINDOW);
        unsigned message=(unsigned)DICT_MESSAGE.message;
        if(message==0x7fe){
            (void)dictionary_backend_ReleaseBuffers();
            dictionary_backend_ReleaseView();
            if(search.storage){native_runtime_free((unsigned)search.storage);search.storage=0;}
            dictionary_backend_Cleanup(0);return 0x7fe;
        }
        if(message==0x806){
            dictionary_backend_ReleaseView();
            (void)dictionary_backend_ReleaseBuffers();
            dictionary_backend_Cleanup(0);
            if(search.storage){native_runtime_free((unsigned)search.storage);search.storage=0;}
            return 1;
        }
        if(message==1){
            native_gui_rectangle close;
            native_gui_SetRect(&close,145,1,158,13);
            if(native_gui_PtInRect(&close,(short)DICT_MESSAGE.lp,(short)(DICT_MESSAGE.lp>>16))){
                dictionary_backend_ReleaseView();
                (void)dictionary_backend_ReleaseBuffers();
                if(search.storage){native_runtime_free((unsigned)search.storage);search.storage=0;}
                dictionary_backend_Cleanup(0);return 1;
            }
        }else if(message!=0x10||DICT_MESSAGE.wp!=28)continue;
        if(dictionary_backend_SearchResults(&search)==0x7fe){
            (void)dictionary_backend_ReleaseBuffers();
            dictionary_backend_ReleaseView();
            if(search.storage){native_runtime_free((unsigned)search.storage);search.storage=0;}
            dictionary_backend_Cleanup(0);return 0x7fe;
        }
    }
}

DICT_FN(native_search_engine)
int native_search_engine(int parent)
{(void)parent;DICT_BYTE(0x22e9520u)=10;return native_dictionary_SearchMain();}

#define DICTIONARY_APP(n,k) \
 DICT_FN(n) int n(int parent){ \
 (void)parent;DICT_BYTE(0x22e9520u)=(k); \
 return native_dictionary_Run((unsigned char)(k),(const char *)0x2206308u); }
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
