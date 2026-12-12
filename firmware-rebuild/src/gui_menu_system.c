/* SPDX-License-Identifier: Apache-2.0 - factory system-menu template. */
#include "gui_menu_records.h"
#include "native_gui_messagebox.h"
unsigned native_runtime_memset(unsigned,unsigned,unsigned);
static int translated_word(unsigned address)
{return(int)(unsigned)native_gui_messagebox_Translate(*(const unsigned char *volatile*)address);}
FN(native_gui_CreateSystemMenu)
int native_gui_CreateSystemMenu(int hwnd,unsigned style)
{
    (void)hwnd;T_GUI_MenuItemInfo info;
    native_runtime_memset((unsigned)&info,0,sizeof info);
    info.type=0;info.id=0;info.TypeData=translated_word(0x2380518);
    int menu=native_gui_CreatePopupMenu(&info);
    native_runtime_memset((unsigned)&info,0,sizeof info);
    if(style&0x20000){
        info.type=0;info.state=0;info.id=0xf020;info.TypeData=translated_word(0x238051c);
        native_gui_InsertMenuItem(menu,0,1,&info);
    }
    if(style&0x10000){
        info.type=0;info.state=(style&0x1000000)?3u:0u;
        info.id=0xf030;info.TypeData=translated_word(0x2380520);
        native_gui_InsertMenuItem(menu,1,1,&info);
        info.type=0;info.state=(style&0x1000000)?0u:3u;
        info.id=0xf120;info.TypeData=translated_word(0x2380524);
        native_gui_InsertMenuItem(menu,2,1,&info);
    }
    info.type=0x800;info.state=0;info.id=0;info.TypeData=0;
    native_gui_InsertMenuItem(menu,3,1,&info);
    info.type=0;info.state=0;info.id=0xf060;info.TypeData=translated_word(0x2380528);
    native_gui_InsertMenuItem(menu,4,1,&info);return menu;
}
