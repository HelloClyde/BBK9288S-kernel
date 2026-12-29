#include "native_settings_text.h"
#include "native_preferences_rom.h"
#include "native_settings_windows.h"
#include "native_launcher_selection.h"
#include "native_screen_layout.h"
#include "native_options_ram.h"
/* SPDX-License-Identifier: Apache-2.0
 * System-settings windows, their typed constructors and modal runners.
 * Resource addresses identify original strings/icons, never code blobs.
 */
#include "system_settings_abi.h"
#include "settings_config_abi.h"
/* C761's launcher receiver returns unsigned32. Preserve that consumer type
 * while widening the SDK U8 setting through an ordinary C conversion. */
__attribute__((used,noinline))
unsigned native_launcher_backend_return_condition(void)
{return native_settings_GetLanguage();}

/* The two-column layout is a ListBox style. The row and column
 * counts are chosen at run time by the actual list control. */
enum {
    PREF_LIST_STYLE = BBK_WS_VISIBLE | BBK_WS_VSCROLL | BBK_STY_LB_NOHSCROLL |
                      BBK_STY_LB_MANUALPAINT | BBK_STY_LB_AUTOCHECK |
                      BBK_STY_LB_USEICON | BBK_STY_LB_MULTICOLUMN | BBK_STY_LB_NOTIFY
};
_Static_assert(PREF_LIST_STYLE==0x080ae201, "settings menu style");
_Static_assert(sizeof(lb_item_info)==16 && offsetof(lb_item_info,string)==4 &&
               offsetof(lb_item_info,check_mark)==8 && offsetof(lb_item_info,icon)==12,
               "settings ADDSTRING payload");
#define PREF_COUNT(t,f) (sizeof(((t *)0)->f) / sizeof(((t *)0)->f[0]))
_Static_assert(PREF_COUNT(struct GuiBank_preferences_labels,menu)==PREF_PAGE_COUNT &&
               PREF_COUNT(struct GuiBank_preferences_labels,title)==PREF_PAGE_COUNT &&
               PREF_COUNT(struct Options,bitmap)==PREF_PAGE_COUNT &&
               PREF_COUNT(struct Options,help)==PREF_PAGE_COUNT, "settings slot count");
#undef PREF_COUNT

FN(native_settings_MainProc)
int native_settings_MainProc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    switch(message){
    case BBK_MSG_CREATE:{
        /* ADDSTRING ignores InsPos; INSERTSTRING is the consumer of that field. */
        lb_item_info item={.check_mark=BBK_FLAG_CM_CHECKED};
        static const unsigned icons[PREF_PAGE_COUNT]={
            [PREF_BACKLIGHT] = BBK_PREF_IMAGE(backlight),
            [PREF_BRIGHTNESS] = BBK_PREF_IMAGE(brightness),
            [PREF_CALIBRATE] = BBK_PREF_IMAGE(calibrate),
            [PREF_BROWSE] = BBK_PREF_IMAGE(browse),
            [PREF_VOLUME] = BBK_PREF_IMAGE(volume),
            [PREF_SHUTDOWN] = BBK_PREF_IMAGE(shutdown),
            [PREF_STANDBY] = BBK_PREF_IMAGE(standby),
            [PREF_KEY_TONE] = BBK_PREF_IMAGE(key_tone),
            [PREF_HANDWRITING] = BBK_PREF_IMAGE(handwriting),
            [PREF_REMINDER] = BBK_PREF_IMAGE(reminder),
            [PREF_VERSION] = BBK_PREF_IMAGE(version)
        };
        SETTINGS_MENU.list=native_gui_CreateWindowEx(BBK_PREF_TEXT(list_class),BBK_PREF_TEXT(empty),
            PREF_LIST_STYLE,0,0x82,0,0,(int)U32(BBK_SCREEN_WIDTH_ADDR),
            (int)(U32(BBK_SCREEN_HEIGHT_ADDR)-40),window,0);
        for(unsigned i=0;i<PREF_PAGE_COUNT;i++){
            item.icon=(int)icons[i];
            item.string=(unsigned char *)BBK_PREF_ROW(menu,i);
            native_gui_SendMessage(SETTINGS_MENU.list,BBK_MSG_LB_ADDSTRING,0,(unsigned)&item);
        }
        native_gui_SendMessage(SETTINGS_MENU.list,BBK_MSG_LB_SETCARETINDEX,0,0);
        native_gui_SetFocus(SETTINGS_MENU.list);
        SETTINGS_MENU.selection_address=native_runtime_malloc(4);
        break;
    }
    case BBK_MSG_KEYDOWN:
        BBK_OPTIONS_RAM.active=1;
        break;
    case PREF_MSG_KEYUP:
        if(!BBK_OPTIONS_RAM.active)return 0;
        BBK_OPTIONS_RAM.active=0;
        if((unsigned short)wp==BBK_SCANCODE_ESCAPE)native_gui_SendMessage(window,BBK_MSG_CLOSE,0,0);
        break;
    case BBK_MSG_COMMAND:
        if((wp>>16)==BBK_SIG_LB_CLICKED){
            BBK_OPTIONS_RAM.active=0;
            unsigned selection=(unsigned)native_gui_SendMessage(SETTINGS_MENU.list,BBK_MSG_LB_GETCARETINDEX,0,0);
            if(selection==PREF_CALIBRATE)native_input_RunCalibration();
            else{
                U32(SETTINGS_MENU.selection_address)=selection;
                native_settings_RunOptions(window,SETTINGS_MENU.selection_address);
            }
        }
        break;
    case PREF_MSG_HELP:
        settings_backend_Help(window,BBK_PREF_TEXT(help_menu));
        break;
    case BBK_MSG_CLOSE:
        if(SETTINGS_MENU.list)native_gui_DestroyControl(SETTINGS_MENU.list);
        if(SETTINGS_MENU.selection_address)native_runtime_free(SETTINGS_MENU.selection_address);
        native_gui_DestroyMainWindow(window);
        native_gui_PostQuitMessage(window);
        break;
    }
    return (unsigned)native_gui_DefaultMainWinProc(window,message,wp,lp);
}

FN(native_settings_BuildMain)
void native_settings_BuildMain(SettingsCreate *p)
{
    p->style=BBK_WS_CAPTION|BBK_WS_VISIBLE;p->exstyle=0;p->caption=BBK_PREF_TEXT(caption);
    p->menu=0;p->icon=0;p->callback=native_settings_MainProc;
    p->left=0;p->top=0;p->right=(int)(U32(BBK_SCREEN_WIDTH_ADDR)-1);
    p->bottom=(int)(U32(BBK_SCREEN_HEIGHT_ADDR)-21);
    p->background=native_gui_GetSysPixelIndex(15);
    p->additional_data=0;p->host=0;
}

FN(native_settings_RunMain)
int native_settings_RunMain(int ignored)
{
    (void)ignored;
    native_message message;SettingsCreate p;
    native_launcher_return_home=0;
    native_settings_BuildMain(&p);
    unsigned window=native_gui_CreateMainWindow(&p);
    native_launcher_settings_window=window;
    if(window==~0u)return (int)window;
    while(native_gui_GetMessage(&message,window)){
        native_gui_TranslateMessage(&message);native_gui_DispatchMessage(&message);
    }
    native_gui_ThrowAwayMessages(window);native_gui_MainWindowCleanup(window);
    return 0;
}

FN(native_settings_BuildOptions)
void native_settings_BuildOptions(SettingsCreate *p,unsigned host,unsigned selection)
{
    p->style=BBK_WS_CAPTION|BBK_WS_VISIBLE;p->exstyle=0;p->caption=BBK_SETTINGS_TEXT(item_class);
    p->menu=0;p->icon=0;p->callback=native_settings_OptionsProc;
    p->left=0;p->top=0;p->right=(int)(U32(BBK_SCREEN_WIDTH_ADDR)-1);
    p->bottom=(int)(U32(BBK_SCREEN_HEIGHT_ADDR)-21);
    p->background=native_gui_GetSysPixelIndex(15);
    p->additional_data=selection;p->host=host;
}

FN(native_settings_RunOptions)
unsigned native_settings_RunOptions(unsigned host,unsigned selection)
{
    native_message message;SettingsCreate p;
    native_settings_BuildOptions(&p,host,selection);
    unsigned window=native_gui_CreateMainWindow(&p);
    if(window==~0u)return window;
    while(native_gui_GetMessage(&message,window)){
        native_gui_TranslateMessage(&message);native_gui_DispatchMessage(&message);
    }
    native_gui_ThrowAwayMessages(window);native_gui_MainWindowCleanup(window);
    return 0;
}

__attribute__((used,aligned(4),section(".bss.native_boot_ram_options")))
volatile struct Options native_boot_ram_options;

__attribute__((used,aligned(4),section(".bss.native_settings_menu")))
volatile struct SettingsMenuState native_settings_menu;
