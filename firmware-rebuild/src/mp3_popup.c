/* SPDX-License-Identifier: Apache-2.0
 * Original 20-byte-item popup list, distinct from the 24-byte icon menu.
 * The modal loop stores its selection in the caller's second data field. */
#include "native_gui_window_calls.h"
#include "native_file_panel_rom.h"
#include "native_mp3_actions.h"

typedef struct {
    unsigned count,items,x,y,direction,style,exstyle,selected;
} mp3_menu;
_Static_assert(offsetof(mp3_menu,count)==offsetof(struct PlayerMenu,count),"player menu count");
_Static_assert(offsetof(mp3_menu,items)==offsetof(struct PlayerMenu,entries),"player menu items");
_Static_assert(offsetof(mp3_menu,x)==offsetof(struct PlayerMenu,x),"player menu x");
_Static_assert(offsetof(mp3_menu,y)==offsetof(struct PlayerMenu,y),"player menu y");
_Static_assert(offsetof(mp3_menu,direction)==offsetof(struct PlayerMenu,args),"player menu direction");
_Static_assert(offsetof(mp3_menu,style)==offsetof(struct PlayerMenu,style),"player menu style");
_Static_assert(offsetof(mp3_menu,exstyle)==offsetof(struct PlayerMenu,flags),"player menu exstyle");
_Static_assert(offsetof(mp3_menu,selected)==offsetof(struct PlayerMenu,extra[0]),"player menu selected");
_Static_assert(sizeof(mp3_menu)==32 && offsetof(mp3_menu,selected)==28,"menu used prefix");
/* The popup initializes these two words on creation. They are not in
 * the startup copy. The fixed access form retains the verified opcodes. */
__attribute__((used,aligned(4),section(".bss.native_mp3_ram_popup_list")))
unsigned volatile native_mp3_ram_popup_list;
__attribute__((used,aligned(4),section(".bss.native_mp3_ram_popup_font")))
TextLogFont *volatile native_mp3_ram_popup_font;
_Static_assert(sizeof(native_mp3_ram_popup_list)==4 && sizeof(native_mp3_ram_popup_font)==4,"popup ABI");
struct PlayerPopupHandles {
    __typeof__(native_mp3_ram_popup_list) list;
    __typeof__(native_mp3_ram_popup_font) font;
};
#define MP3_POPUP (*(volatile struct PlayerPopupHandles *)0x22f8040u)
#define MENU_LIST MP3_POPUP.list
#define MENU_FONT MP3_POPUP.font
_Static_assert(sizeof(struct PlayerPopupHandles)==8 && offsetof(struct PlayerPopupHandles,font)==4,"popup RAM pair");


RM_FN(native_mp3_CreateMenuList)
unsigned native_mp3_CreateMenuList(int window,const volatile mp3_menu *menu,TextLogFont *volatile *out)
{
    unsigned rect[4];
    native_gui_GetClientRect(window,rect);
    unsigned list=native_gui_CreateWindowEx(BBK_FD_ROM(listbox),BBK_FD_ROM(listbox),0x08128001u,0,100,
        rect[0],rect[1],rect[2]-rect[0]+1u,rect[3]-rect[1]+1u,window,0);
    if(list==~0u)return list;
    TextLogFont *font=native_gui_CreateLogFont(0,(const signed char *)BBK_FD_ROM(song),
        (const signed char *)BBK_FD_ROM(gbk),'r','r','n','c','n','n',12,0);
    *out=font;
    native_gui_SendMessage(list,0x131,0,(unsigned)font);
    native_gui_SendMessage(list,0xf1a0,0,12);
    for(unsigned i=0;i<menu->count;i++)
        native_gui_SendMessage(list,0xf180,0,menu->items+20u*i);
    native_gui_SendMessage(list,0xf186,menu->selected,0);
    return list;
}

RM_FN(native_mp3_MenuProc)
int native_mp3_MenuProc(int window,int message,unsigned wp,unsigned lp)
{
    switch(message){
    case 0x60:{
        MENU_LIST=0;
        MENU_FONT=0;
        const volatile mp3_menu *menu=(const volatile mp3_menu *)native_gui_GetWindowAdditionalData(window);
        unsigned list=native_mp3_CreateMenuList(window,menu,&MENU_FONT);
        MENU_LIST=list;
        if(list==~0u){
            MENU_LIST=0;
            native_gui_PostMessage(window,0x66,0,0);
        }else native_gui_SetFocus(MENU_LIST);
        break;
    }
    case 0xb1:native_gui_UpdateWindow(MENU_LIST,1);break;
    case 0x66:{
        if(wp==0xff)RM_W(native_gui_GetWindowAdditionalData2(window))=(unsigned)-2;
        unsigned list=MENU_LIST;
        if(list)native_gui_DestroyControl(list);
        TextLogFont *font=MENU_FONT;
        if(font)native_gui_DestroyLogFont(font);
        native_gui_DestroyMainWindow(window);
        native_gui_PostQuitMessage(window);
        native_gui_ThrowAwayMessages(window);
        return 0;
    }
    case 0x120:
        if((unsigned short)wp==100 && (wp>>16)==7){
            int selection=native_gui_SendMessage(MENU_LIST,0xf188,0,0);
            if(selection!=-1){
                native_gui_GetWindowAdditionalData(window);
                RM_W(native_gui_GetWindowAdditionalData2(window))=selection;
                native_gui_PostMessage(window,0x66,0,0);
            }
        }
        break;
    case 0x10:
        if(wp!=1)break;
        RM_W(native_gui_GetWindowAdditionalData2(window))=(unsigned)-2;
        /* fall through */
    case 0x31:native_gui_PostMessage(window,0x66,0,0);break;
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}

RM_FN(native_mp3_SelectMenu)
int native_mp3_SelectMenu(unsigned address,volatile unsigned *live,int parent)
{
    const volatile mp3_menu *menu=(const volatile mp3_menu *)address;
    volatile int result=-1;
    volatile native_gui_main_create create;
    create.style=menu->style;
    create.exstyle=menu->exstyle;
    create.caption=BBK_FD_ROM(empty);
    create.menu=0;
    create.icon=0;
    create.callback=native_mp3_MenuProc;
    if(!menu->items)return -1;
    unsigned longest=0;
    for(unsigned i=0;i<menu->count;i++){
        if(longest<=native_runtime_strlen(menu->items+20u*i))
            longest=native_runtime_strlen(menu->items+20u*i);
    }
    unsigned w=6u*longest+8u,h=12u*menu->count+12u,rect[4];
    native_gui_GetClientRect(parent,rect);
    unsigned direction=menu->direction;
    if(!direction){
        if(menu->y-h<rect[1])return -1;
        unsigned y=menu->y;
        create.bottom=y;
        create.top=y-h;
    }else if(direction==1){
        if(menu->y+h>rect[3])return -1;
        unsigned y=menu->y;
        create.top=y;
        create.bottom=y+h;
    }
    /* Stock skips the left assignment on an over-wide template and leaves
     * vertical fields untouched for directions outside the 0/1 contract. */
    if(menu->x+w<=rect[2])create.left=menu->x;
    else if(rect[2]-w>=rect[0])create.left=rect[2]-w;
    create.right=(unsigned)create.left+w;
    create.background=native_gui_GetSysPixelIndex(15);
    create.additional_data=address;
    create.host=parent;
    unsigned popup=native_gui_CreateMainWindow((void *)&create);
    if(popup==~0u){
        *live=0;
        return -1;
    }
    *live=popup;
    native_gui_SetWindowAdditionalData2(popup,(unsigned)&result);
    native_message message;
    while(native_gui_GetMessage(&message,popup)){
        native_gui_TranslateMessage(&message);
        native_gui_DispatchMessage(&message);
    }
    native_gui_MainWindowCleanup(popup);
    *live=0;
    return result;
}
