/* SPDX-License-Identifier: Apache-2.0 - factory system-menu template. */
#include "gui_menu_records.h"
#include "native_menu_bar_protocol.h"
#include "native_gui_messagebox.h"
#include "native_gui_dialog_state.h"
#include "native_runtime_bytes.h"
static int translated_word(enum NativeGuiDialogLabel id)
{return(int)(unsigned)native_gui_messagebox_Translate(native_gui_locale_original[id]);}
FN(native_gui_CreateSystemMenu)
int native_gui_CreateSystemMenu(int hwnd,unsigned style)
{
    (void)hwnd;T_GUI_MenuItemInfo info;
    native_runtime_memset((unsigned)&info,0,sizeof info);
    info.type=BAR_TYPE_FLAG_MN_STRING;
    info.id=0;
    info.TypeData=translated_word(GUI_LABEL_OPERATIONS);
    int menu=native_gui_CreatePopupMenu(&info);
    native_runtime_memset((unsigned)&info,0,sizeof info);
    /* Fixed positions even when one of the optional buttons is absent.
     * MAXIMIZE and RESTORE both exist when the maximize box is present. */
    if(style&DEFAULT_WS_MINIMIZEBOX){
        info.type=BAR_TYPE_FLAG_MN_STRING;
        info.state=BAR_STA_FLAG_MN_ENABLED;
        info.id=BAR_SYSMNC_MINIMIZE;
        info.TypeData=translated_word(GUI_LABEL_MINIMIZE);
        native_gui_InsertMenuItem(menu,0,1,&info);
    }
    if(style&DEFAULT_WS_MAXIMIZEBOX){
        info.type=BAR_TYPE_FLAG_MN_STRING;
        info.state=(style&DEFAULT_WS_MAXIMIZE)?DRAW_STA_FLAG_MN_DISABLED:BAR_STA_FLAG_MN_ENABLED;
        info.id=BAR_SYSMNC_MAXIMIZE;
        info.TypeData=translated_word(GUI_LABEL_MAXIMIZE);
        native_gui_InsertMenuItem(menu,1,1,&info);
        info.type=BAR_TYPE_FLAG_MN_STRING;
        info.state=(style&DEFAULT_WS_MAXIMIZE)?BAR_STA_FLAG_MN_ENABLED:DRAW_STA_FLAG_MN_DISABLED;
        info.id=BAR_SYSMNC_RESTORE;
        info.TypeData=translated_word(GUI_LABEL_RESTORE);
        native_gui_InsertMenuItem(menu,2,1,&info);
    }
    info.type=DRAW_TYPE_FLAG_MN_SEPARATOR;
    info.state=BAR_STA_FLAG_MN_ENABLED;
    info.id=0;
    info.TypeData=0;
    native_gui_InsertMenuItem(menu,3,1,&info);
    info.type=BAR_TYPE_FLAG_MN_STRING;
    info.state=BAR_STA_FLAG_MN_ENABLED;
    info.id=DEFAULT_SYSMNC_CLOSE;
    info.TypeData=translated_word(GUI_LABEL_CLOSE);
    native_gui_InsertMenuItem(menu,4,1,&info);return menu;
}
