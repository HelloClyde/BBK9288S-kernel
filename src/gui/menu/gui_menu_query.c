/* SPDX-License-Identifier: Apache-2.0 - exact native menu state/query API. */
#include "native_menu_bar_fields.h"
#include "native_window_fields.h"
#include "gui_menu_records.h"
#include "native_menu_query_protocol.h"
FN(native_gui_IsMenu)
unsigned native_gui_IsMenu(int m)
{return menu_kind((unsigned)m)==NATIVE_MENU_TAG?(unsigned)menu_subkind((unsigned)m):0;}
FN(native_gui_GetMenuItemCount)
int native_gui_GetMenuItemCount(int handle)
{
    unsigned m=(unsigned)handle;if(menu_kind(m)!=NATIVE_MENU_TAG)return -3;
    int k=menu_subkind(m);if(k!=NATIVE_MENU_BAR&&k!=NATIVE_MENU_POPUP)return -4;
    volatile native_gui_menu_item *p=children(m);int count=0;
    while(p){p=p->next;count=(int)((unsigned)count+1u);}return count;
}
FN(native_gui_menu_Lookup)
volatile native_gui_menu_item *native_gui_menu_Lookup(int handle,int target,unsigned by_position)
{
    unsigned m=(unsigned)handle;if(menu_kind(m)!=NATIVE_MENU_TAG)return 0;
    int k=menu_subkind(m);if(k!=NATIVE_MENU_BAR&&k!=NATIVE_MENU_POPUP)return 0;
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
    unsigned m=(unsigned)handle;if(menu_kind(m)!=NATIVE_MENU_TAG)return -3;
    int k=menu_subkind(m);if(k!=NATIVE_MENU_BAR&&k!=NATIVE_MENU_POPUP)return -4;
    volatile native_gui_menu_item *p=children(m);int index=0;
    while(p){if(index==target)return(int)p->id;p=p->next;index=(int)((unsigned)index+1u);}return -5;
}
FN(native_gui_GetPopupSubMenu)
int native_gui_GetPopupSubMenu(int m)
{return menu_kind((unsigned)m)==NATIVE_MENU_TAG&&menu_subkind((unsigned)m)==NATIVE_MENU_POPUP?(int)MWORD(m,MENU_POPUP_FIRST):0;}
FN(native_gui_GetSubMenu)
int native_gui_GetSubMenu(int handle,int target)
{
    unsigned m=(unsigned)handle;if(menu_kind(m)!=NATIVE_MENU_TAG)return 0;
    int k=menu_subkind(m);if(k!=NATIVE_MENU_BAR&&k!=NATIVE_MENU_POPUP)return 0;
    volatile native_gui_menu_item *p=children(m);int index=0;
    while(p){if(index==target)return(int)p->child;p=p->next;index=(int)((unsigned)index+1u);}return 0;
}
FN(native_gui_GetMenuItemInfo)
int native_gui_GetMenuItemInfo(int handle,int target,unsigned by_position,T_GUI_MenuItemInfo *info)
{
    volatile native_gui_menu_item *m=native_gui_menu_Lookup(handle,target,by_position);if(!m)return -4;
    if(info->mask&QUERY_FLAG_MII_CHECKMARKS){info->hBmpChecked=m->image_a;info->hBmpUnchecked=m->image_b;}
    if(info->mask&QUERY_FLAG_MII_DATA)info->ItemData=(int)m->item_data;
    if(info->mask&QUERY_FLAG_MII_ID)info->id=(int)m->id;
    if(info->mask&QUERY_FLAG_MII_STATE)info->state=m->state;
    if(info->mask&QUERY_FLAG_MII_SUBMENU)info->hSubMenu=(int)m->child;
    if(info->mask&QUERY_FLAG_MII_TYPE){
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
    if(info->mask&QUERY_FLAG_MII_CHECKMARKS){m->image_a=info->hBmpChecked;m->image_b=info->hBmpUnchecked;}
    if(info->mask&QUERY_FLAG_MII_DATA)m->item_data=(unsigned)info->ItemData;
    if(info->mask&QUERY_FLAG_MII_ID)m->id=(unsigned)info->id;
    if(info->mask&QUERY_FLAG_MII_STATE)m->state=info->state;
    if(info->mask&QUERY_FLAG_MII_SUBMENU)m->child=(unsigned)info->hSubMenu;
    if(info->mask&QUERY_FLAG_MII_TYPE){
        if(owns_text(m->flags))native_gui_caption_free((unsigned)m->text);
        m->flags=info->type;copy_item_text(m,info);
    }
    return 0;
}
FN(native_gui_EnableMenuItem)
unsigned native_gui_EnableMenuItem(int handle,int target,unsigned flags)
{
    volatile native_gui_menu_item *m=native_gui_menu_Lookup(handle,target,flags&QUERY_FLAG_MN_BYPOSITION);if(!m)return ~0u;
    /* Preserve the full input on the store, including BYPOSITION.
     * Only the previous low nibble is returned. */
    unsigned old=m->state;
    m->state=(old&~(unsigned)NATIVE_MENU_LOW_NIBBLE)|flags;
    return old&NATIVE_MENU_LOW_NIBBLE;
}
FN(native_gui_CheckMenuRadioItem)
int native_gui_CheckMenuRadioItem(int handle,int first,int last,int selected,unsigned flags)
{
    volatile native_gui_menu_item *m=native_gui_menu_Lookup(handle,first,flags&QUERY_FLAG_MN_BYPOSITION);if(!m)return -4;
    int index=first;
    while(m){
        /* Radio selection uses HILITE. The CHECKED bit survives. */
        m->flags|=QUERY_TYPE_FLAG_MN_RADIOCHECK;
        unsigned state=m->state&~(unsigned)NATIVE_MENU_RADIO_NIBBLE;
        int n=(flags&QUERY_FLAG_MN_BYPOSITION)?index:(int)m->id;
        if(n==selected)state|=QUERY_STA_FLAG_MN_HILITE;
        m->state=state;
        if(n==last)break;
        m=m->next;index=(int)((unsigned)index+1u);
    }
    return 0;
}
FN(native_gui_SetMenuItemBitmaps)
int native_gui_SetMenuItemBitmaps(int handle,int target,unsigned flags,T_GUI_Bitmap *unchecked,T_GUI_Bitmap *checked)
{
    volatile native_gui_menu_item *m=native_gui_menu_Lookup(handle,target,flags&QUERY_FLAG_MN_BYPOSITION);if(!m)return -4;
    m->image_a=checked;m->image_b=unchecked;return 0;
}
FN(native_gui_SetMenu)
int native_gui_SetMenu(int hwnd,int menu)
{
    unsigned w=native_gui_internal_CheckedMainWindow((unsigned)hwnd);if(!w)return 0;
    unsigned old=MWORD(w,offsetof(struct NativeWindowFields,menu));MWORD(w,offsetof(struct NativeWindowFields,menu))=(unsigned)menu;MWORD(menu,MENU_BAR_OFFSET(owner))=(unsigned)hwnd;return(int)old;
}
FN(native_gui_GetMenu)
int native_gui_GetMenu(int hwnd)
{unsigned w=native_gui_internal_CheckedMainWindow((unsigned)hwnd);return w?(int)MWORD(w,offsetof(struct NativeWindowFields,menu)):0;}
FN(native_gui_GetSystemMenu)
int native_gui_GetSystemMenu(int hwnd,unsigned recreate)
{
    unsigned w=native_gui_internal_CheckedMainWindow((unsigned)hwnd);if(!w)return 0;
    if(recreate)MWORD(w,offsetof(struct NativeWindowFields,system_menu))=(unsigned)native_gui_CreateSystemMenu(hwnd,MWORD(w,offsetof(struct NativeWindowFields,style)));return(int)MWORD(w,offsetof(struct NativeWindowFields,system_menu));
}
