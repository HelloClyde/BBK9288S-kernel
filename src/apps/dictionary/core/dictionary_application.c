#include "native_dictionary_labels_rom.h"
#include "native_dictionary_event_ram.h"
#include "native_dictionary_page_ram.h"
#include "native_dictionary_panel_ram.h"
#include "native_dictionary_catalog_ram.h"
#include "native_dictionary_view_ram.h"
#include "native_screen_layout.h"
#include "native_dictionary_query_controllers.h"
#include "native_dictionary_source_selector.h"

DICT_FN(native_dictionary_SetContextText)
void native_dictionary_SetContextText(const char *text)
{ *(const char * volatile *)BBK_DICT_HELP_TEXT=text; }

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
    create->caption=BBK_DICT_ERRORS_ROM(key_test);create->menu=0;create->icon=0;
    create->callback=native_dictionary_WindowProc;
    create->left=0;create->top=0;
    create->right=(int)(DICT_WORD(BBK_SCREEN_WIDTH_ADDR)-1u);
    create->bottom=(int)(DICT_WORD(BBK_SCREEN_HEIGHT_ADDR)-21u);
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
    native_dictionary_Reset();
    (void)native_runtime_strcpy(BBK_DICT_VIEW_ADDR(current_path),(unsigned)name);
    DICT_WORD(BBK_DICT_ROWS_ADDR(source_offset))=source_data;
    DICT_SOURCE=native_dictionary_OpenSource((int)DICT_WINDOW,(const char *)BBK_DICT_VIEW_ADDR(current_path),DICT_KIND);
    /* Both failures deliberately retain the original cleanup behavior. */
    if(DICT_SOURCE==255)return -1;
    int result=native_dictionary_RunResults(0);
    native_dictionary_ReleaseView();
    (void)native_dictionary_ReleaseBuffers();
    native_dictionary_Cleanup(0);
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
    native_dictionary_Reset();
    (void)native_runtime_strcpy(BBK_DICT_VIEW_ADDR(current_path),(unsigned)query);
    DICT_SOURCE=native_dictionary_OpenSource((int)DICT_WINDOW,(const char *)BBK_DICT_VIEW_ADDR(current_path),DICT_KIND);
    if(DICT_SOURCE==255){
        (void)native_runtime_sprintf(warning,(const char *)BBK_DICT_CONFIG_ROM(missing_pattern),
                  *(const char * volatile *)(BBK_DICT_NAMES_RAM(source_labels)+4u*DICT_KIND));
        (void)native_gui_MessageBox(0,(const signed char *)warning,(const signed char *)BBK_DICT_CONFIG_ROM(prompt_title),0x100000u);
        native_dictionary_ReleaseView();
        (void)native_dictionary_ReleaseBuffers();
        native_dictionary_Cleanup(0);
        return 0xffff;
    }
    for(;;){
        if(DICT_KIND<=9)DICT_BYTE(BBK_DICT_VIEW_SOURCE(requested_kind))=DICT_KIND;
        native_dictionary_SetContextText((const char *)BBK_DICT_CONFIG_ROM(help_picture));
        (void)native_dictionary_SelectSource((int)DICT_WINDOW,DICT_SOURCE);
        DICT_WORD(BBK_DICT_TEXT_RAM(main_font))=0;
        DICT_BYTE(BBK_DICT_MENU_ADDR(field_7bb3))=0;
        (void)native_gui_GetMessage((native_message *)BBK_DICT_CURRENT_EVENT,DICT_WINDOW);
        unsigned message=(unsigned)DICT_MESSAGE.message;
        int action;
        if(message==0x7fe){
            (void)native_dictionary_ReleaseBuffers();
            native_dictionary_ReleaseView();
            native_dictionary_Cleanup(0);
            return 0x7fe;
        }
        if(message==0x806){
            native_dictionary_ReleaseView();
            (void)native_dictionary_ReleaseBuffers();
            native_dictionary_Cleanup(0);
            return 0x806;
        }
        if(message==1){
            native_gui_rectangle lookup,history,close;
            native_gui_SetRect(&lookup,68,191,111,214);
            native_gui_SetRect(&history,113,191,155,214);
            native_gui_SetRect(&close,145,1,158,13);
            int x=(short)DICT_MESSAGE.lp,y=(short)(DICT_MESSAGE.lp>>16);
            if(native_gui_PtInRect(&history,x,y))action=native_dictionary_RunHistory();
            else if(native_gui_PtInRect(&lookup,x,y))action=native_dictionary_RunLookup();
            else if(native_gui_PtInRect(&close,x,y)){
                native_dictionary_ReleaseView();
                (void)native_dictionary_ReleaseBuffers();
                native_dictionary_Cleanup(0);
                return 0x806;
            }else action=native_dictionary_RunResults(0);
        }else if(message==0x10){
            if(DICT_MESSAGE.wp==0x69)action=native_dictionary_RunLookup();
            else if(DICT_MESSAGE.wp==0x6a)action=native_dictionary_RunHistory();
            else if(DICT_MESSAGE.wp==28)action=native_dictionary_RunResults(0);
            else continue;
        }else continue;
        if(action==0x7fe){
            (void)native_dictionary_ReleaseBuffers();
            native_dictionary_ReleaseView();
            native_dictionary_Cleanup(0);
            return 0x7fe;
        }
    }
}
