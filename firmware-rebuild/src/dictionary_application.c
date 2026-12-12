#include "native_dictionary_apps.h"

DICT_FN(native_dictionary_SetContextText)
void native_dictionary_SetContextText(const char *text)
{ *(const char * volatile *)0x22f5c78u=text; }

DICT_FN(native_dictionary_WindowProc)
int native_dictionary_WindowProc(int window,int message,unsigned wp,unsigned lp)
{
    if(message==0xb0)return 0;
    if(message==0x66){
        (void)native_gui_DestroyMainWindow(DICT_WINDOW);
        (void)native_gui_PostQuitMessage(DICT_WINDOW);
        return 0;
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}

DICT_FN(native_dictionary_BuildWindow)
void native_dictionary_BuildWindow(volatile native_gui_main_create *create)
{
    create->style=0x08000000u;create->exstyle=0;
    create->caption=0x22064d8u;create->menu=0;create->icon=0;
    create->callback=native_dictionary_WindowProc;
    create->left=0;create->top=0;
    create->right=(int)(DICT_WORD(0x23806d4u)-1u);
    create->bottom=(int)(DICT_WORD(0x23806d8u)-21u);
    create->background=native_gui_GetSysPixelIndex(15);
    create->additional_data=0;create->host=0;
}

DICT_FN(native_dictionary_OpenDownloaded)
int native_dictionary_OpenDownloaded(const char *name,unsigned source_data)
{
    native_gui_main_create create;
    native_dictionary_BuildWindow(&create);
    DICT_WINDOW=native_gui_CreateMainWindow(&create);
    if(DICT_WINDOW==~0u)return -1;
    (void)native_gui_ShowWindow(DICT_WINDOW,1);
    DICT_DC=(unsigned)native_gui_GetClientDC(DICT_WINDOW);
    if(DICT_FONT){native_gui_DestroyLogFont((struct T_GUI_LogFont *)DICT_FONT);DICT_FONT=0;}
    DICT_FONT=(unsigned)native_gui_SetHdcFont((int)DICT_DC,0);
    DICT_KIND=11;
    dictionary_backend_Reset();
    (void)native_runtime_strcpy(0x2386d80u,(unsigned)name);
    DICT_WORD(0x23874acu)=source_data;
    DICT_SOURCE=dictionary_backend_OpenSource((int)DICT_WINDOW,(const char *)0x2386d80u,DICT_KIND);
    /* Both failures deliberately retain the original cleanup behavior. */
    if(DICT_SOURCE==255)return -1;
    int result=dictionary_backend_RunResults(0);
    dictionary_backend_ReleaseView();
    (void)dictionary_backend_ReleaseBuffers();
    dictionary_backend_Cleanup(0);
    return result==0x7fe?0x7fe:0;
}

DICT_FN(native_dictionary_Run)
int native_dictionary_Run(unsigned char kind,const char *query)
{
    char warning[50];
    (void)native_runtime_memset((unsigned)warning,0,50);
    DICT_KIND=kind;
    if(kind<=9){
        native_gui_main_create create;
        native_dictionary_BuildWindow(&create);
        DICT_WINDOW=native_gui_CreateMainWindow(&create);
        if(DICT_WINDOW==~0u)return 0;
        (void)native_gui_ShowWindow(DICT_WINDOW,1);
        DICT_DC=(unsigned)native_gui_GetClientDC(DICT_WINDOW);
        if(DICT_FONT){native_gui_DestroyLogFont((struct T_GUI_LogFont *)DICT_FONT);DICT_FONT=0;}
        DICT_FONT=(unsigned)native_gui_SetHdcFont((int)DICT_DC,0);
    }
    dictionary_backend_Reset();
    (void)native_runtime_strcpy(0x2386d80u,(unsigned)query);
    DICT_SOURCE=dictionary_backend_OpenSource((int)DICT_WINDOW,(const char *)0x2386d80u,DICT_KIND);
    if(DICT_SOURCE==255){
        (void)native_runtime_sprintf(warning,(const char *)0x220630cu,
                  *(const char * volatile *)(0x2387e20u+4u*DICT_KIND));
        (void)native_gui_MessageBox(0,(const signed char *)warning,(const signed char *)0x2206324u,0x100000u);
        dictionary_backend_ReleaseView();
        (void)dictionary_backend_ReleaseBuffers();
        dictionary_backend_Cleanup(0);
        return 0xffff;
    }
    for(;;){
        if(DICT_KIND<=9)DICT_BYTE(0x22e9520u)=DICT_KIND;
        native_dictionary_SetContextText((const char *)0x2205a98u);
        (void)dictionary_backend_SelectSource((int)DICT_WINDOW,DICT_SOURCE);
        DICT_WORD(0x2387e9cu)=0;
        DICT_BYTE(0x2387bb3u)=0;
        (void)native_gui_GetMessage((native_message *)0x22f5c0cu,DICT_WINDOW);
        unsigned message=(unsigned)DICT_MESSAGE.message;
        int action;
        if(message==0x7fe){
            (void)dictionary_backend_ReleaseBuffers();
            dictionary_backend_ReleaseView();
            dictionary_backend_Cleanup(0);
            return 0x7fe;
        }
        if(message==0x806){
            dictionary_backend_ReleaseView();
            (void)dictionary_backend_ReleaseBuffers();
            dictionary_backend_Cleanup(0);
            return 0x806;
        }
        if(message==1){
            native_gui_rectangle lookup,history,close;
            native_gui_SetRect(&lookup,68,191,111,214);
            native_gui_SetRect(&history,113,191,155,214);
            native_gui_SetRect(&close,145,1,158,13);
            int x=(short)DICT_MESSAGE.lp,y=(short)(DICT_MESSAGE.lp>>16);
            if(native_gui_PtInRect(&history,x,y))action=dictionary_backend_RunHistory();
            else if(native_gui_PtInRect(&lookup,x,y))action=dictionary_backend_RunLookup();
            else if(native_gui_PtInRect(&close,x,y)){
                dictionary_backend_ReleaseView();
                (void)dictionary_backend_ReleaseBuffers();
                dictionary_backend_Cleanup(0);
                return 0x806;
            }else action=dictionary_backend_RunResults(0);
        }else if(message==0x10){
            if(DICT_MESSAGE.wp==0x69)action=dictionary_backend_RunLookup();
            else if(DICT_MESSAGE.wp==0x6a)action=dictionary_backend_RunHistory();
            else if(DICT_MESSAGE.wp==28)action=dictionary_backend_RunResults(0);
            else continue;
        }else continue;
        if(action==0x7fe){
            (void)dictionary_backend_ReleaseBuffers();
            dictionary_backend_ReleaseView();
            dictionary_backend_Cleanup(0);
            return 0x7fe;
        }
    }
}
