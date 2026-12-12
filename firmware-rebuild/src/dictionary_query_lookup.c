/* SPDX-License-Identifier: Apache-2.0 - complete original219-instruction
 * RunLookup policy in ordinary C. Business/GUI providers below are explicit
 * unrecovered boundaries; no call to the original RunLookup is made. */
#include "native_dictionary_query_lookup.h"

typedef struct {
    unsigned rows[125];
    char caption[20];
    native_dictionary_lookup_view view;
} native_dictionary_lookup_work;
_Static_assert(offsetof(native_dictionary_lookup_work,caption)==500 &&
    offsetof(native_dictionary_lookup_work,view)==520 &&
    sizeof(native_dictionary_lookup_work)==564,"native SP+8/1FC/210 objects");

static __attribute__((always_inline)) inline int query_add32(int a,int b)
{return (int)((unsigned)a+(unsigned)b);}
static __attribute__((always_inline)) inline int query_sub32(int a,int b)
{return (int)((unsigned)a-(unsigned)b);}
static __attribute__((always_inline)) inline void query_no_rows(void)
{
    unsigned color=native_gui_GetSysPixelIndex(15);
    int height=(int)DICT_WORD(0x23806d8u);
    int dc=(int)DICT_DC;
    int width=(int)DICT_WORD(0x23806d4u);
    native_dictionary_FillBackground(dc,0,0,width,height,color);
    (void)dictionary_query_ShowMessage((const char *)0x2206330u);
}

DICT_FN(native_dictionary_RunLookup)
int native_dictionary_RunLookup(void)
{
    native_dictionary_lookup_work work;
    (void)native_runtime_memset((unsigned)work.rows,0,500);
    (void)native_runtime_memset((unsigned)work.caption,0,20);
    (void)native_runtime_memset((unsigned)&work.view,0,44);
    unsigned char count=dictionary_query_ReadSavedRows(DICT_KIND,work.rows,0,100);
    if(count==255)return 0x806;
    if(!count){query_no_rows();return 0x806;}

    dictionary_query_InitializeView(&work.view);
    work.view.flags32[3]=1;
    unsigned char kind=DICT_KIND;
    int selection,outcome;

query_again:
    DICT_BYTE(0x238739du)=12;
    DICT_KIND=kind;
    const char *name=dictionary_query_SourceName(kind);
    (void)native_runtime_strcpy((unsigned)work.caption,(unsigned)name);
    unsigned action=DICT_BYTE(0x238739du);
    unsigned suffix=DICT_WORD(0x2387b3cu+action*4u);
    (void)native_runtime_strcat((unsigned)work.caption,suffix);
    work.view.caption=work.caption;
    (void)dictionary_query_ConfigureSource((const char *)0x2386d80u,DICT_KIND,0);
    count=dictionary_query_ReadSavedRows(DICT_KIND,work.rows,0,100);
    work.view.rows=work.rows;
    work.view.row_count=count;
    native_dictionary_SetContextText((const char *)0x2205c40u);
    selection=dictionary_query_RunLookupView(&work.view);
    /* Original7FAA is CALL.D GetMessage: its delay slot saves the modal
     * R4 into callee-saved R1 BEFORE entering GetMessage. Its Boolean result
     * is discarded. Do not replace this row index with the queue result. */
    (void)native_gui_GetMessage((native_message *)0x22f5c0cu,DICT_WINDOW);

    if(DICT_MESSAGE.message==0x7fe){
        (void)native_gui_PostMessage((int)DICT_WINDOW,0x7fe,DICT_MESSAGE.wp,DICT_MESSAGE.lp);
        native_dictionary_ReleaseView();
        (void)native_dictionary_ReleaseBuffers();
        return 0x7fe;
    }
    if(DICT_MESSAGE.message==0x7fc){
        (void)dictionary_query_ApplyListAction(selection,0);
        count=dictionary_query_ReadSavedRows(DICT_KIND,work.rows,0,100);
        if(count==255)goto cancel;
        if(!count){query_no_rows();goto cancel;}
        dictionary_query_InitializeView(&work.view);
        if(query_add32(work.view.position,work.view.scroll)>=(int)count)
            work.view.scroll=query_sub32((int)count,query_add32(work.view.position,1));
        /* Preserve the original possibly negative scroll; no new clamp. */
        goto query_again;
    }
    if(DICT_MESSAGE.message==0x806){
        (void)native_gui_PostMessage((int)DICT_WINDOW,0x806,DICT_MESSAGE.wp,DICT_MESSAGE.lp);
        goto cancel;
    }
    if(DICT_MESSAGE.message==0x10 && DICT_MESSAGE.wp==1)goto cancel;

    DICT_WORD(0x2387498u)=dictionary_query_SourceCount(DICT_KIND);
    unsigned row=*(const volatile unsigned *)((unsigned)work.rows+((unsigned)selection<<2));
    outcome=(short)dictionary_query_RunDetail(row,0);
    if(outcome==0x7fe)return 0x7fe;
    if(DICT_MESSAGE.wp!=1){
        native_dictionary_ReleaseView();
        outcome=dictionary_backend_RunResults((unsigned short)DICT_MESSAGE.wp);
        if(outcome==0x7fe)return outcome;
    }
    if(outcome!=0x804){
        DICT_BYTE(0x22f5b69u)=0;
        goto query_again;
    }
    unsigned char *output=(unsigned char *)DICT_WORD(0x2386d74u);
    output[0]=(unsigned char)DICT_MESSAGE.wp;
    output=(unsigned char *)DICT_WORD(0x2386d74u);
    output[1]=0;
    DICT_BYTE(0x22f5b69u)=1;
    return 0x804;

cancel:
    native_dictionary_ReleaseView();
    (void)native_dictionary_ReleaseBuffers();
    return 0x806;
}
