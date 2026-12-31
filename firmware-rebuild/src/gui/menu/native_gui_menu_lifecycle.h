#ifndef NATIVE_GUI_MENU_LIFECYCLE_H
#define NATIVE_GUI_MENU_LIFECYCLE_H
#include "native_gui_menu_paint.h"
#ifndef GUI_MENU_LIFECYCLE_USE_SDK_TYPES
typedef struct T_GUI_MenuItemInfo {
    unsigned mask,type,state;
    int id,hSubMenu;
    T_GUI_Bitmap *hBmpChecked,*hBmpUnchecked;
    int ItemData,TypeData,cch;
} T_GUI_MenuItemInfo;
typedef struct T_GUI_Rect {int left,top,right,bottom;} T_GUI_Rect;
#endif
_Static_assert(sizeof(T_GUI_MenuItemInfo)==40&&__builtin_offsetof(T_GUI_MenuItemInfo,TypeData)==32,"SDK menu producer");
int native_gui_CreateMenu(void);
int native_gui_CreatePopupMenu(T_GUI_MenuItemInfo*);
int native_gui_CreateSystemMenu(int,unsigned);
int native_gui_InsertMenuItem(int,int,unsigned,T_GUI_MenuItemInfo*);
int native_gui_RemoveMenu(int,int,unsigned);
int native_gui_DeleteMenu(int,int,unsigned);
int native_gui_DestroyMenu(int);
unsigned native_gui_IsMenu(int);
int native_gui_SetMenu(int,int);
int native_gui_GetMenu(int);
void native_gui_DrawMenuBar(int);
int native_gui_GetMenuBarItemRect(int,int,T_GUI_Rect*);
unsigned native_gui_HiliteMenuBarItem(int,int,unsigned);
int native_gui_GetMenuItemCount(int);
int native_gui_GetMenuItemID(int,int);
int native_gui_GetMenuItemInfo(int,int,unsigned,T_GUI_MenuItemInfo*);
int native_gui_GetPopupSubMenu(int);
int native_gui_StripPopupHead(int);
int native_gui_GetSubMenu(int,int);
int native_gui_GetSystemMenu(int,unsigned);
unsigned native_gui_EnableMenuItem(int,int,unsigned);
int native_gui_CheckMenuRadioItem(int,int,int,int,unsigned);
int native_gui_SetMenuItemBitmaps(int,int,unsigned,T_GUI_Bitmap*,T_GUI_Bitmap*);
int native_gui_SetMenuItemInfo(int,int,unsigned,T_GUI_MenuItemInfo*);
volatile native_gui_menu_item *native_gui_menu_Lookup(int,int,unsigned);
int native_gui_menu_InsertList(volatile native_gui_menu_item*,volatile native_gui_menu_item*,int,unsigned);
void native_gui_menu_DestroyItem(volatile native_gui_menu_item*);
volatile native_gui_menu_item *native_gui_menu_RemoveList(volatile native_gui_menu_item*,int,unsigned);
volatile native_gui_menu_item *native_gui_menu_DeleteList(volatile native_gui_menu_item*,int,unsigned);
int native_gui_menu_NextBarIndex(unsigned,int);
int native_gui_menu_PrevBarIndex(unsigned,int);
int native_gui_menu_BarRect(unsigned,volatile native_gui_rectangle*);
int native_gui_menu_BarHit(unsigned,int,int);
void native_gui_menu_ClearHilite(volatile native_gui_menu_item*);
#endif
