/* Original dictionary application control flow. Resource addresses refer to
 * original strings/data, never embedded executable firmware bytes. */
#ifndef NATIVE_DICTIONARY_APPS_H
#define NATIVE_DICTIONARY_APPS_H
#include "native_sprintf.h"
#include "native_dictionary_event_ram.h"
#include "native_dictionary_catalog_ram.h"
#include "native_dictionary_navigation_ram.h"
#include "native_dictionary_view_ram.h"
#include "native_launcher.h"
#include "native_runtime.h"
#include "native_gui_messagebox_api.h"
#define DICT_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define DICT_WORD(a) (*(volatile unsigned *)(unsigned)(a))
#define DICT_BYTE(a) (*(volatile unsigned char *)(unsigned)(a))
#define DICT_WINDOW DICT_WORD(BBK_DICT_NAV_ADDR(ui.window))
#define DICT_DC DICT_WORD(BBK_DICT_NAV_ADDR(ui.dc))
#define DICT_FONT DICT_WORD(BBK_DICT_MENU_ADDR(font))
#define DICT_KIND DICT_BYTE(BBK_DICT_VIEW_ADDR(kind))
#define DICT_SOURCE DICT_BYTE(BBK_DICT_VIEW_ADDR(selected_source))
#define DICT_MESSAGE (*(volatile native_message *)BBK_DICT_CURRENT_EVENT)

/* The raw search frame contains separately initialized fields. Undecoded
 * fields are not initialized merely to make a comparison deterministic. */
typedef struct native_dictionary_search {
    unsigned opaque00;
    char *text;
    char *query;
    unsigned char mode,opaque0d[3];
    void *storage,*cursor;
    unsigned active,opaque1c[6],flags;
    int window;
} native_dictionary_search;
_Static_assert(sizeof(native_dictionary_search)==60,"search frame60");
_Static_assert(offsetof(native_dictionary_search,text)==4 &&
               offsetof(native_dictionary_search,query)==8 &&
               offsetof(native_dictionary_search,mode)==12 &&
               offsetof(native_dictionary_search,storage)==16 &&
               offsetof(native_dictionary_search,cursor)==20 &&
               offsetof(native_dictionary_search,active)==24 &&
               offsetof(native_dictionary_search,flags)==52 &&
               offsetof(native_dictionary_search,window)==56,"observed search fields");

struct T_GUI_LogFont;
void native_gui_DestroyLogFont(struct T_GUI_LogFont *);
struct T_GUI_LogFont *native_gui_SetHdcFont(int,unsigned char);
void native_gui_SetRect(volatile native_gui_rectangle *,int,int,int,int);

int native_dictionary_WindowProc(int,int,unsigned,unsigned);
void native_dictionary_BuildWindow(volatile native_gui_main_create *);
void native_dictionary_SetContextText(const char *);
int native_dictionary_Run(unsigned char,const char *);
int native_dictionary_OpenDownloaded(const char *,unsigned);
int native_dictionary_SearchMain(void);
int native_search_engine(int);
int native_longman_contemporary(int);
int native_longman_bilingual(int);
int native_longman_100k(int);
int native_new_english_chinese(int);
int native_modern_chinese(int);
int native_idiom_dictionary(int);
int native_phrase_dictionary(int);
int native_new_words(int);
int native_modern_chinese_english(int);
int native_classical_chinese(int);
#endif
