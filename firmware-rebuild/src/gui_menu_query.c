/* SPDX-License-Identifier: Apache-2.0 - exact native menu state/query API. */
#include "gui_menu_records.h"
FN(native_gui_IsMenu)
unsigned native_gui_IsMenu(int m)
{return menu_kind((unsigned)m)==2?(unsigned)menu_subkind((unsigned)m):0;}
FN(native_gui_GetMenuItemCount)
int native_gui_GetMenuItemCount(int handle)
{
    unsigned m=(unsigned)handle;if(menu_kind(m)!=2)return -3;
    int k=menu_subkind(m);if(k!=33&&k!=34)return -4;
    volatile native_gui_menu_item *p=children(m);int count=0;
    while(p){p=p->next;count=(int)((unsigned)count+1u);}return count;
}
FN(native_gui_menu_Lookup)
volatile native_gui_menu_item *native_gui_menu_Lookup(int handle,int target,unsigned by_position)
{
    unsigned m=(unsigned)handle;if(menu_kind(m)!=2)return 0;
    int k=menu_subkind(m);if(k!=33&&k!=34)return 0;
    volatile native_gui_menu_item *p=children(m);int index=0;
    while(p){
        if(by_position?index==target:p->id==(unsigned)target)return p;
        p=p->next;index=(int)((unsigned)index+1u);
    }
    return 0;
}
FN(native_gui_GetMenuItemID)
int native_gui_GetMenuItemID(int handle,int target)
{
    unsigned m=(unsigned)handle;if(menu_kind(m)!=2)return -3;
    int k=menu_subkind(m);if(k!=33&&k!=34)return -4;
    volatile native_gui_menu_item *p=children(m);int index=0;
    while(p){if(index==target)return(int)p->id;p=p->next;index=(int)((unsigned)index+1u);}return -5;
}
FN(native_gui_GetPopupSubMenu)
int native_gui_GetPopupSubMenu(int m)
{return menu_kind((unsigned)m)==2&&menu_subkind((unsigned)m)==34?(int)MWORD(m,36):0;}
FN(native_gui_GetSubMenu)
int native_gui_GetSubMenu(int handle,int target)
{
    unsigned m=(unsigned)handle;if(menu_kind(m)!=2)return 0;
    int k=menu_subkind(m);if(k!=33&&k!=34)return 0;
    volatile native_gui_menu_item *p=children(m);int index=0;
    while(p){if(index==target)return(int)p->private36;p=p->next;index=(int)((unsigned)index+1u);}return 0;
}
FN(native_gui_GetMenuItemInfo)
int native_gui_GetMenuItemInfo(int handle,int target,unsigned by_position,T_GUI_MenuItemInfo *info)
{
    volatile native_gui_menu_item *m=native_gui_menu_Lookup(handle,target,by_position);if(!m)return -4;
    if(info->mask&8){info->hBmpChecked=m->image_a;info->hBmpUnchecked=m->image_b;}
    if(info->mask&0x20)info->ItemData=(int)m->submenu;
    if(info->mask&2)info->id=(int)m->id;
    if(info->mask&1)info->state=m->state;
    if(info->mask&4)info->hSubMenu=(int)m->private36;
    if(info->mask&0x10){
        info->type=m->flags;
        if(!m->flags)native_runtime_strncpy((unsigned)info->TypeData,(unsigned)m->text,(unsigned)info->cch);
        else info->TypeData=(int)(unsigned)m->text;
    }
    return 0;
}
FN(native_gui_SetMenuItemInfo)
int native_gui_SetMenuItemInfo(int handle,int target,unsigned by_position,T_GUI_MenuItemInfo *info)
{
    volatile native_gui_menu_item *m=native_gui_menu_Lookup(handle,target,by_position);if(!m)return -4;
    if(info->mask&8){m->image_a=info->hBmpChecked;m->image_b=info->hBmpUnchecked;}
    if(info->mask&0x20)m->submenu=(unsigned)info->ItemData;
    if(info->mask&2)m->id=(unsigned)info->id;
    if(info->mask&1)m->state=info->state;
    if(info->mask&4)m->private36=(unsigned)info->hSubMenu;
    if(info->mask&0x10){
        if(owns_text(m->flags))native_gui_caption_free((unsigned)m->text);
        m->flags=info->type;copy_item_text(m,info);
    }
    return 0;
}
FN(native_gui_EnableMenuItem)
unsigned native_gui_EnableMenuItem(int handle,int target,unsigned flags)
{
    volatile native_gui_menu_item *m=native_gui_menu_Lookup(handle,target,flags&0x400);if(!m)return ~0u;
    unsigned old=m->state;m->state=(old&~15u)|flags;return old&15u;
}
FN(native_gui_CheckMenuRadioItem)
int native_gui_CheckMenuRadioItem(int handle,int first,int last,int selected,unsigned flags)
{
    volatile native_gui_menu_item *m=native_gui_menu_Lookup(handle,first,flags&0x400);if(!m)return -4;
    int index=first;
    while(m){
        m->flags|=0x200;unsigned state=m->state&0xffffff0fu;
        int n=(flags&0x400)?index:(int)m->id;
        if(n==selected)state|=0x80;m->state=state;
        if(n==last)break;
        m=m->next;index=(int)((unsigned)index+1u);
    }
    return 0;
}
FN(native_gui_SetMenuItemBitmaps)
int native_gui_SetMenuItemBitmaps(int handle,int target,unsigned flags,T_GUI_Bitmap *unchecked,T_GUI_Bitmap *checked)
{
    volatile native_gui_menu_item *m=native_gui_menu_Lookup(handle,target,flags&0x400);if(!m)return -4;
    m->image_a=checked;m->image_b=unchecked;return 0;
}
FN(native_gui_SetMenu)
int native_gui_SetMenu(int hwnd,int menu)
{
    unsigned w=native_gui_internal_CheckedMainWindow((unsigned)hwnd);if(!w)return 0;
    unsigned old=MWORD(w,48);MWORD(w,48)=(unsigned)menu;MWORD(menu,4)=(unsigned)hwnd;return(int)old;
}
FN(native_gui_GetMenu)
int native_gui_GetMenu(int hwnd)
{unsigned w=native_gui_internal_CheckedMainWindow((unsigned)hwnd);return w?(int)MWORD(w,48):0;}
FN(native_gui_GetSystemMenu)
int native_gui_GetSystemMenu(int hwnd,unsigned recreate)
{
    unsigned w=native_gui_internal_CheckedMainWindow((unsigned)hwnd);if(!w)return 0;
    if(recreate)MWORD(w,56)=(unsigned)native_gui_CreateSystemMenu(hwnd,MWORD(w,36));return(int)MWORD(w,56);
}
