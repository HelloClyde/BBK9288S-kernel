/* SPDX-License-Identifier: Apache-2.0
 * Original 20-byte-item popup list, distinct from the 24-byte icon menu.
 * The modal loop stores its selection in the caller's second data field. */
#include "native_gui_window_calls.h"
#include "native_file_panel_rom.h"
#include "native_mp3_actions.h"
#include "native_gui_listbox_options.h"

enum { MP3_POPUP_LIST_ID=100, MP3_POPUP_ROW_BYTES=20, MP3_POPUP_ROW_HEIGHT=12 };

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
/* The two NOLOAD objects are shared across successive menus. Creation
 * clears both before list allocation. Closing destroys the handles and
 * leaves both words in place until another window is created. */
__attribute__((used,aligned(4),section(".bss.native_mp3_ram_popup_list")))
unsigned volatile native_mp3_ram_popup_list;
__attribute__((used,aligned(4),section(".bss.native_mp3_ram_popup_font")))
TextLogFont *volatile native_mp3_ram_popup_font;
_Static_assert(sizeof(native_mp3_ram_popup_list)==4 && sizeof(native_mp3_ram_popup_font)==4,"popup ABI");

RM_FN(native_mp3_CreateMenuList)
unsigned native_mp3_CreateMenuList(int window,const volatile mp3_menu *menu,TextLogFont *volatile *out)
{
    unsigned rect[4];
    native_gui_GetClientRect(window,rect);
    unsigned list=native_gui_CreateWindowEx(BBK_FD_ROM(listbox),BBK_FD_ROM(listbox),0x08128001u,0,MP3_POPUP_LIST_ID,
        rect[0],rect[1],rect[2]-rect[0]+1u,rect[3]-rect[1]+1u,window,0);
    if(list==~0u)return list;
    TextLogFont *font=native_gui_CreateLogFont(0,(const signed char *)BBK_FD_ROM(song),
        (const signed char *)BBK_FD_ROM(gbk),'r','r','n','c','n','n',MP3_POPUP_ROW_HEIGHT,0);
    *out=font;
    native_gui_SendMessage(list,BBK_MSG_SETFONT,0,(unsigned)font);
    native_gui_SendMessage(list,BBK_MSG_LB_SETITEMHEIGHT,0,MP3_POPUP_ROW_HEIGHT);
    for(unsigned i=0;i<menu->count;i++)
        native_gui_SendMessage(list,BBK_MSG_LB_ADDSTRING,0,menu->items+MP3_POPUP_ROW_BYTES*i);
    native_gui_SendMessage(list,BBK_MSG_LB_SETCURSEL,menu->selected,0);
    return list;
}

static void create_popup_list(int window)
{
    native_mp3_ram_popup_list=0;
    native_mp3_ram_popup_font=0;
    const volatile mp3_menu *menu=(const volatile mp3_menu *)native_gui_GetWindowAdditionalData(window);
    unsigned list=native_mp3_CreateMenuList(window,menu,&native_mp3_ram_popup_font);
    native_mp3_ram_popup_list=list;
    if(list==~0u){
        native_mp3_ram_popup_list=0;
        native_gui_PostMessage(window,BBK_MSG_CLOSE,0,0);
    }else native_gui_SetFocus(native_mp3_ram_popup_list);
}

/* SelectMenu installs its signed result slot before dispatching.
 * A focus loss posts CLOSE without overwriting the current selection. */
static inline volatile int *popup_selection(int window)
{
    return (volatile int *)native_gui_GetWindowAdditionalData2(window);
}

RM_FN(native_mp3_MenuProc)
int native_mp3_MenuProc(int window,int message,unsigned wp,unsigned lp)
{
    if(message==BBK_MSG_CREATE){
        create_popup_list(window);
        return native_gui_DefaultMainWinProc(window,message,wp,lp);
    }
    switch(message){
    case BBK_MSG_PAINT:
        native_gui_UpdateWindow(native_mp3_ram_popup_list,1);
        break;
    case BBK_MSG_CLOSE:{
        if(wp==0xff)*popup_selection(window)=-2;
        unsigned list=native_mp3_ram_popup_list;
        if(list)native_gui_DestroyControl(list);
        TextLogFont *font=native_mp3_ram_popup_font;
        if(font)native_gui_DestroyLogFont(font);
        native_gui_DestroyMainWindow(window);
        native_gui_PostQuitMessage(window);
        native_gui_ThrowAwayMessages(window);
        return 0;
    }
    case BBK_MSG_COMMAND:
        if((unsigned short)wp==MP3_POPUP_LIST_ID && (wp>>16)==BBK_SIG_LB_CLICKED){
            int selection=native_gui_SendMessage(native_mp3_ram_popup_list,BBK_MSG_LB_GETCURSEL,0,0);
            if(selection!=-1){
                native_gui_GetWindowAdditionalData(window);
                *popup_selection(window)=selection;
                native_gui_PostMessage(window,BBK_MSG_CLOSE,0,0);
            }
        }
        break;
    case BBK_MSG_KEYDOWN:
        if(wp!=BBK_SCANCODE_ESCAPE)break;
        *popup_selection(window)=-2;
        /* fall through */
    case BBK_MSG_KILLFOCUS:
        native_gui_PostMessage(window,BBK_MSG_CLOSE,0,0);
        break;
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
        if(longest<=native_runtime_strlen(menu->items+MP3_POPUP_ROW_BYTES*i))
            longest=native_runtime_strlen(menu->items+MP3_POPUP_ROW_BYTES*i);
    }
    unsigned w=6u*longest+8u;
    unsigned h=MP3_POPUP_ROW_HEIGHT*menu->count+12u;
    unsigned rect[4];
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
