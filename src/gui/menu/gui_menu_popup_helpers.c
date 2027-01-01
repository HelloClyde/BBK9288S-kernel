/* SPDX-License-Identifier: Apache-2.0 - original popup navigation and glyphs. */
#include "native_gui_core_resources.h"
#include "native_gui_heap_storage.h"
#include "native_gui_menu_popup.h"
#include "native_popup_drawing.h"
#include "native_gui_window_calls.h"
int native_gui_SendMessage(int,int,unsigned,unsigned);
static int metric(int i){return native_gui_messagebox_GetMainWinMetrics(i);}
static volatile native_gui_menu_item *first(volatile native_gui_menu_track *t)
{volatile native_gui_menu_item *p=t->menu;return menu_subkind((unsigned)p)==NATIVE_MENU_POPUP?item(p->child):p;}
FN(native_gui_menu_CheckBitmap)
T_GUI_Bitmap *native_gui_menu_CheckBitmap(const volatile native_gui_menu_item *p)
{

    /* Bitmap-and-string items keep both images in the item. Ordinary
     * check and radio images use a second, highlighted frame at +64. */
    if(p->flags&DRAW_TYPE_FLAG_MN_BMPSTRING)return p->state&DRAW_STA_FLAG_MN_CHECKED?p->image_a:p->image_b;
    if(!(p->state&DRAW_STA_FLAG_MN_CHECKED))return 0;
    unsigned address;
    if(p->flags&DRAW_TYPE_FLAG_MN_RADIOCHECK){
        address=p->state&DRAW_STA_FLAG_MN_DISABLED?GUI_CONTROL_IMAGE(radio_disabled):GUI_CONTROL_IMAGE(radio);
    }else address=p->state&DRAW_STA_FLAG_MN_DISABLED?GUI_CONTROL_IMAGE(check_disabled):GUI_CONTROL_IMAGE(check);
    if(p->state&DRAW_STA_FLAG_MN_HILITE)address+=64;
    return(T_GUI_Bitmap*)address;
}
FN(native_gui_menu_ArrowBitmap)
T_GUI_Bitmap *native_gui_menu_ArrowBitmap(const volatile native_gui_menu_item *p)
{
    unsigned address=p->state&DRAW_STA_FLAG_MN_DISABLED?GUI_CONTROL_IMAGE(submenu_disabled):GUI_CONTROL_IMAGE(submenu);
    if(p->state&DRAW_STA_FLAG_MN_HILITE)address+=64;
    return(T_GUI_Bitmap*)address;
}
FN(native_gui_menu_HitTrack)
volatile native_gui_menu_track *native_gui_menu_HitTrack(volatile native_gui_menu_track *p,int x,int y)
{
    for(;p;p=p->previous)if(native_gui_PtInRect((const volatile Rect*)p,x,y))return p;
    return 0;
}
FN(native_gui_menu_HitItem)
volatile native_gui_menu_item *native_gui_menu_HitItem(volatile native_gui_menu_track *t,int x,int y)
{
    volatile native_gui_menu_item *p=t->menu;
    Rect r={t->left,add32(t->top,metric(DRAW_MWM_MENUTOPMARGIN)),t->right,0};
    r.bottom=add32(r.top,(int)p->cached_width);
    if(native_gui_PtInRect(&r,x,y))return p;
    r.top=add32(r.top,(int)p->cached_width);
    p=menu_subkind((unsigned)p)==NATIVE_MENU_POPUP?item(p->child):p->next;
    for(;p;p=p->next){
        r.bottom=add32(r.top,(int)p->cached_width);
        if(native_gui_PtInRect(&r,x,y))return p;
        r.top=r.bottom;
    }
    return 0;
}
FN(native_gui_menu_OpenChild)
int native_gui_menu_OpenChild(volatile native_gui_menu_track *t,unsigned menu,int x,int y)
{
    volatile native_gui_menu_track *p=(volatile native_gui_menu_track*)native_gui_block_alloc((unsigned)&native_gui_menu_tracking_pool);
    p->left=x;p->top=y;p->menu=item(menu);p->menu_bar=t->menu_bar;
    p->selected=0;p->window=t->window;p->flags=t->flags;p->next=0;p->previous=0;
    return native_gui_SendMessage(0,DRAW_MSG_TRACKPOPUPMENU,0,(unsigned)p);
}
FN(native_gui_menu_NextPopup)
volatile native_gui_menu_item *native_gui_menu_NextPopup(volatile native_gui_menu_track *t,volatile native_gui_menu_item *p)
{
    volatile native_gui_menu_item *head=first(t);
    p=p&&p->next?p->next:head;
    while(p&&(p->flags&DRAW_TYPE_FLAG_MN_SEPARATOR))p=p->next;
    if(!p){p=head;while(p&&(p->flags&DRAW_TYPE_FLAG_MN_SEPARATOR))p=p->next;}
    return p;
}
FN(native_gui_menu_PreviousNode)
volatile native_gui_menu_item *native_gui_menu_PreviousNode(volatile native_gui_menu_item *head,volatile native_gui_menu_item *p)
{
    if(head==p)return 0;
    for(;head;head=head->next)if(head->next==p)return head;
    return 0;
}
FN(native_gui_menu_PrevPopup)
volatile native_gui_menu_item *native_gui_menu_PrevPopup(volatile native_gui_menu_track *t,volatile native_gui_menu_item *p)
{
    volatile native_gui_menu_item *head=first(t);
    do{p=native_gui_menu_PreviousNode(head,p);}while(p&&(p->flags&DRAW_TYPE_FLAG_MN_SEPARATOR));
    if(!p){
        p=head;
        if(head&&head->next)while(p&&p->next)p=p->next;
        while(p&&(p->flags&DRAW_TYPE_FLAG_MN_SEPARATOR))p=native_gui_menu_PreviousNode(head,p);
    }
    return p;
}
FN(native_gui_menu_ItemY)
int native_gui_menu_ItemY(volatile native_gui_menu_track *t,volatile native_gui_menu_item *target)
{
    volatile native_gui_menu_item *p=t->menu;int y=add32(t->top,metric(DRAW_MWM_MENUTOPMARGIN));
    if(p==target)return y;
    y=add32(y,(int)p->cached_width);
    p=menu_subkind((unsigned)p)==NATIVE_MENU_POPUP?item(p->child):p->next;
    while(p&&p!=target){y=add32(y,(int)p->cached_width);p=p->next;}
    return p?y:0;
}
