/* SPDX-License-Identifier: Apache-2.0
 * Complete original source-selector UI. Static/compile draft only.
 * Images are encoded image data, not T_GUI_Bitmap descriptors or code.
 */
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_event_ram.h"
#include "native_dictionary_page_ram.h"
#include "native_dictionary_search_ram.h"
#include "native_dictionary_navigation_ram.h"
#include "native_screen_layout.h"
#include "native_dictionary_source_selector.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define SS_WORD(a) (*(volatile unsigned*)(unsigned)(a))
#define SS_BYTE(a) (*(volatile unsigned char*)(unsigned)(a))
#define SS_EVENT SS_WORD(BBK_DICT_SESSION(message))
#define SS_WPARAM SS_WORD(BBK_DICT_SESSION(wp))
#define SS_LPARAM SS_WORD(BBK_DICT_SESSION(lp))

FN(native_dictionary_BuildSourceSelector)
void native_dictionary_BuildSourceSelector(volatile native_gui_main_create *info)
{
    info->style=0x08000000u;info->exstyle=0;info->caption=BBK_DICT_SEARCH_ROM(empty);
    info->menu=0;info->icon=0;
    info->callback=native_dictionary_SourceSelectorProc;
    info->left=0;info->top=0;
    /* Original right is the full screen width, not width minus one. */
    info->right=(int)SS_WORD(BBK_SCREEN_WIDTH_ADDR);
    info->bottom=(int)(SS_WORD(BBK_SCREEN_HEIGHT_ADDR)-21u);
    info->background=native_gui_GetSysPixelIndex(15);
    info->additional_data=0;info->host=SS_WORD(BBK_DICT_NAV_ADDR(ui.window));
}

FN(native_dictionary_SourceSelectorProc)
int native_dictionary_SourceSelectorProc(int window,int message,unsigned wp,unsigned lp)
{
    switch(message){
    case 0xb1:{
        volatile DC *dc=native_gui_BeginPaint((unsigned)window);
        unsigned index=SS_BYTE(BBK_DICT_VIEW_SOURCE(requested_kind));
        unsigned char *image=*(unsigned char*volatile*)(BBK_DICT_SEARCH_OPTIONS(images)+4u*index);
        native_gui_PutImageArea((int)(unsigned)dc,0,0,
            (int)SS_WORD(BBK_SCREEN_WIDTH_ADDR),(int)(SS_WORD(BBK_SCREEN_HEIGHT_ADDR)-20u),image);
        native_gui_EndPaint((unsigned)window,dc);
        break;
    }
    case 0x10:{
        unsigned key=(unsigned short)wp;
        if(key==28u||key==105u||key==106u){
            SS_EVENT=0x10;SS_WPARAM=wp;
            /* LP remains the selector entry's zero, or the prior case1
             * value. The factory does not store a new LP for these keys. */
            native_gui_PostMessage(window,0x66,0,0);
        }else if(key==1u){
            SS_EVENT=0x806;
            native_gui_PostMessage(window,0x66,0,0);
        }
        break;
    }
    case 1:
        SS_EVENT=1;SS_WPARAM=wp;SS_LPARAM=lp;
        native_gui_PostMessage(window,0x66,0,0);
        break;
    case 0x7fd:
        native_gui_Help(window,(unsigned char*)SS_WORD(BBK_DICT_HELP_TEXT));
        break;
    case 0x7fe:
        SS_EVENT=0x7fe;
        native_gui_PostMessage(window,0x66,0,0);
        break;
    case 0x66:
        native_gui_DestroyMainWindow((unsigned)window);
        native_gui_PostQuitMessage((unsigned)window);
        return 0;
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}

FN(native_dictionary_SelectSource)
int native_dictionary_SelectSource(int parent,unsigned raw_source)
{
    native_gui_main_create info;native_message message;
    SS_BYTE(BBK_DICT_SESSION(source))=(unsigned char)raw_source;
    /* Original clears only LP; event ID and WP deliberately retain state. */
    SS_LPARAM=0;
    native_dictionary_BuildSourceSelector(&info);
    unsigned window=native_gui_CreateMainWindow(&info);
    /* No invented create-failure path. Factory failure domain is unproven
     * and must be guarded before unsafe GetMessage/Cleanup on bad handles. */
    while(native_gui_GetMessage(&message,window)){
        native_gui_TranslateMessage(&message);native_gui_DispatchMessage(&message);
    }
    native_gui_MainWindowCleanup(window);
    (void)native_gui_EmptyMessages(parent);
    native_gui_PostMessage(parent,(int)SS_EVENT,SS_WPARAM,SS_LPARAM);
    return (int)SS_LPARAM;
}
