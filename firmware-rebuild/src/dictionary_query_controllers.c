/* Ordinary C recovery of complete 2047c8a/2048178/204c1ae bodies.
 * Static/compile draft only; normal providers named dictionary_query_* are
 * explicit unresolved boundaries, not trampolines to original bodies. */
#include "native_dictionary_query_controllers.h"
#define Q_WORD(a) DICT_WORD(a)
#define Q_BYTE(a) DICT_BYTE(a)
#define Q_HALF(a) (*(volatile unsigned short *)(unsigned)(a))
#define Q_RESULTS (*(volatile native_dictionary_result_view *)0x22f5af4u)
#define Q_MESSAGE ((native_message *)0x22f5c0cu)
#define Q_PATH ((const char *)0x2386d80u)
#define Q_SCREEN_W ((int)Q_WORD(0x23806d4u))
#define Q_SCREEN_H ((int)Q_WORD(0x23806d8u))

DICT_FN(native_dictionary_RunResults)
int native_dictionary_RunResults(int raw_character)
{
    unsigned short character=(unsigned short)raw_character,next_character=0;
    Q_WORD(0x2387498u)=dictionary_query_KindWord(DICT_KIND);
    dictionary_query_InitResultState(DICT_SOURCE);
    (void)dictionary_query_HistoryOpen();
    native_runtime_memset(0x22f5af8u,0,50);
    native_runtime_memcpy(0x22f5af8u,(unsigned)&character,2);
    for(;;){
        Q_RESULTS.caption=dictionary_query_KindLabel(DICT_KIND);
        Q_RESULTS.word124=dictionary_query_KindWord(DICT_KIND);
        unsigned char source=native_dictionary_OpenSource((int)DICT_WINDOW,Q_PATH,DICT_KIND);
        DICT_SOURCE=source;
        Q_RESULTS.source114=source;
        Q_RESULTS.flag116=1;
        Q_BYTE(0x23874a8u)=1;
        (void)dictionary_query_Configure(Q_PATH,DICT_KIND,0);
        unsigned selected=dictionary_query_SelectResult((int)DICT_WINDOW,
                            (native_dictionary_result_view *)0x22f5af4u);
        Q_BYTE(0x23874a8u)=0;
        (void)native_gui_GetMessage(Q_MESSAGE,DICT_WINDOW);
        int event=DICT_MESSAGE.message;
        if(event==0x7fe){
            (void)dictionary_query_HistoryClose();
            native_gui_PostMessage((int)DICT_WINDOW,DICT_MESSAGE.message,
                                   DICT_MESSAGE.wp,DICT_MESSAGE.lp);
            return event;
        }
        if(event==0x10 && DICT_MESSAGE.wp==1){
            (void)dictionary_query_HistoryClose();
            return -1;
        }
        if(DICT_KIND<=9)(void)dictionary_query_HistoryPush(DICT_KIND,selected);
        unsigned short result=(unsigned short)dictionary_query_RunViewer(selected,0);
        if(result==0x7fe){
            (void)dictionary_query_HistoryClose();
            return (int)result;
        }
        if(result==0x806 && DICT_MESSAGE.message==0x11){
            next_character=(unsigned short)DICT_MESSAGE.wp;
            native_runtime_memset(0x22f5af8u,0,100);
            native_runtime_memcpy(0x22f5af8u,(unsigned)&next_character,2);
            Q_RESULTS.flag117=1;
        }else Q_RESULTS.flag117=0;
    }
}

/* The original local objects occupy SP+8..579. Only their original explicit
 * ranges are cleared; the two padding pairs retain indeterminate contents. */
typedef struct history_work {
    unsigned items[125];
    char caption[20];
    unsigned char character_bytes[2],opaque522[2];
    native_dictionary_history_view view;
    unsigned short character;
    unsigned char opaque570[2];
} history_work;
_Static_assert(sizeof(history_work)==572 && offsetof(history_work,view)==524 &&
               offsetof(history_work,character)==568,"original history local-region layout");

static void history_empty_message(void)
{
    unsigned pixel=native_gui_GetSysPixelIndex(15);
    native_dictionary_FillBackground((int)DICT_DC,0,0,Q_SCREEN_W,Q_SCREEN_H,pixel);
    (void)dictionary_query_HistoryMessage((const char *)0x220633cu);
}

DICT_FN(native_dictionary_RunHistory)
int native_dictionary_RunHistory(void)
{
    history_work work;
    native_runtime_memset((unsigned)work.items,0,500);
    native_runtime_memset((unsigned)work.caption,0,20);
    native_runtime_memset((unsigned)work.character_bytes,0,2);
    work.character=0;
    native_runtime_memset((unsigned)&work.view,0,44);
    unsigned count=(unsigned char)dictionary_query_HistoryRead(DICT_KIND,work.items,0,100);
    if(count==255)return 0x806;
    if(count==0){history_empty_message();return 0x806;}
    dictionary_query_InitHistoryView(&work.view);
    work.view.flags32[3]=1;
    unsigned char saved_kind=DICT_KIND;
    for(;;){
        Q_BYTE(0x238739du)=11;
        DICT_KIND=saved_kind;
        native_runtime_strcpy((unsigned)work.caption,
                             (unsigned)dictionary_query_KindLabel(saved_kind));
        native_runtime_strcat((unsigned)work.caption,
            ((volatile unsigned *)0x2387b3cu)[Q_BYTE(0x238739du)]);
        work.view.caption=work.caption;
        (void)dictionary_query_Configure(Q_PATH,DICT_KIND,0);
        count=(unsigned char)dictionary_query_HistoryRead(DICT_KIND,work.items,0,100);
        work.view.rows=work.items;
        work.view.row_count=(unsigned short)count;
        native_dictionary_SetContextText((const char *)0x2205d3cu);
        int selected_index=dictionary_query_RunHistoryView(&work.view);
        /* 20482f2 is GetMessage's delay slot: it saves the PRE-CALL R4,
         * hence the modal result above, not GetMessage's return value. */
        (void)native_gui_GetMessage(Q_MESSAGE,DICT_WINDOW);
        int event=DICT_MESSAGE.message;
        if(event==0x7fe){
            native_gui_PostMessage((int)DICT_WINDOW,event,DICT_MESSAGE.wp,DICT_MESSAGE.lp);
            return 0x7fe;
        }
        if(event==0x7fc){
            (void)dictionary_query_DeleteHistory((unsigned)selected_index,1);
            count=(unsigned char)dictionary_query_HistoryRead(DICT_KIND,work.items,0,100);
            if(count==255)break;
            if(count==0){history_empty_message();break;}
            dictionary_query_InitHistoryView(&work.view);
            if((int)((unsigned)work.view.scroll+(unsigned)work.view.position)>=(int)count)
                work.view.scroll=(int)(count-((unsigned)work.view.position+1u));
            continue;
        }
        if(event==0x806){
            native_gui_PostMessage((int)DICT_WINDOW,event,DICT_MESSAGE.wp,DICT_MESSAGE.lp);
            break;
        }
        if(event==0x10 && DICT_MESSAGE.wp==1)break;
        Q_WORD(0x2387498u)=dictionary_query_KindWord(DICT_KIND);
        int result=(short)dictionary_query_RunViewer(work.items[(unsigned)selected_index],0);
        if(result==0x7fe)return 0x7fe;
        if(DICT_MESSAGE.wp!=1){
            work.character=(unsigned short)DICT_MESSAGE.wp;
            native_runtime_memcpy((unsigned)work.character_bytes,(unsigned)&work.character,2);
            DICT_SOURCE=work.character_bytes[1]>0x80 ? 1:0;
            native_dictionary_ReleaseView();
            result=native_dictionary_RunResults((unsigned short)DICT_MESSAGE.wp);
            if(result==0x7fe)return result;
        }
        if(result!=0x804){Q_RESULTS.flag117=0;continue;}
        ((volatile unsigned char *)Q_WORD(0x2386d74u))[0]=(unsigned char)DICT_MESSAGE.wp;
        ((volatile unsigned char *)Q_WORD(0x2386d74u))[1]=0;
        Q_RESULTS.flag117=1;
        return 0x804;
    }
    (void)native_dictionary_ReleaseBuffers();
    native_dictionary_ReleaseView();
    return 0x806;
}

DICT_FN(native_dictionary_SearchResults)
int native_dictionary_SearchResults(native_dictionary_search *search)
{
    /* Original callee-saved R2 starts at zero and has no nonzero writer.
     * Its conditional font destroy is unreachable under the ordinary ABI. */
    struct T_GUI_LogFont *temporary_font=0;
    for(;;){
        native_dictionary_SetContextText((const char *)0x2205910u);
        search->active=1;
        (void)dictionary_query_RunSearchView((int)DICT_WINDOW,search);
        (void)native_gui_GetMessage(Q_MESSAGE,DICT_WINDOW);
        int result=DICT_MESSAGE.message;
        if(result==0x10){
            if(DICT_MESSAGE.wp==1)return -1;
            if(DICT_MESSAGE.wp!=28)continue;
            native_gui_SetInstantPaint(1);
            unsigned pixel=native_gui_GetSysPixelIndex(15);
            native_dictionary_FillBackground((int)DICT_DC,0,20,
                                             Q_SCREEN_W,Q_SCREEN_H-37,pixel);
            struct T_GUI_LogFont *font=(struct T_GUI_LogFont *)DICT_FONT;
            if(font){
                native_gui_DestroyLogFont(font);
                DICT_FONT=0;
            }
            DICT_FONT=(unsigned)native_gui_SetHdcFont((int)DICT_DC,0);
            native_gui_TextOutLen((int)DICT_DC,10,110,(const signed char *)0x22065a8u,-1);
            native_gui_SetInstantPaint(0);
            if(temporary_font){native_gui_DestroyLogFont(temporary_font);temporary_font=0;}
            result=(unsigned short)dictionary_query_RunSearchSelection(search);
        }
        if(result!=0x7fe)continue;
        if(search->storage){native_runtime_free((unsigned)search->storage);search->storage=0;}
        return 0x7fe;
    }
}
