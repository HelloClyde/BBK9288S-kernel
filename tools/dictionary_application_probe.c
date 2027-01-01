/* Test caller using the original SDK's actual AppEntry/PFUN record. */
#include "native_dictionary_apps.h"
typedef unsigned U;
static volatile U *const state=(volatile U*)0x270b000u;
static const AppEntry apps[11]={
    {.pfun=native_search_engine},
    {.pfun=native_longman_contemporary},
    {.pfun=native_longman_bilingual},
    {.pfun=native_longman_100k},
    {.pfun=native_new_english_chinese},
    {.pfun=native_modern_chinese},
    {.pfun=native_idiom_dictionary},
    {.pfun=native_phrase_dictionary},
    {.pfun=native_new_words},
    {.pfun=native_modern_chinese_english},
    {.pfun=native_classical_chinese}
};
__attribute__((used,noinline)) int dictionary_app_test_PFUN(U index,int parent)
{return apps[index].pfun(parent);}
static void dictionary_app_test_idle(T_MSG_pMsgQueue queue,T_BOOL is_return)
{
    (void)queue;(void)is_return;
    ++state[0];
    if(state[0]>24)return;
    U window=native_gui_GetActiveWindow();
    state[1]=window;
    if(window)(void)native_gui_PostMessage((int)window,0x66,0,0);
}
_Static_assert(__builtin_types_compatible_p(__typeof__(&dictionary_app_test_idle),T_MSG_IdleHandler),"genuine idle callback");
__attribute__((used,noinline)) unsigned dictionary_app_test_install(void)
{
    T_MSG_pMsgQueue queue=(T_MSG_pMsgQueue)0x2293138;
    unsigned old=(U)queue->OnIdle;
    queue->OnIdle=dictionary_app_test_idle;
    return old;
}
