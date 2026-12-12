/* SPDX-License-Identifier: Apache-2.0 - original popup navigation and glyphs. */
#include "native_gui_menu_popup.h"
int native_gui_messagebox_GetMainWinMetrics(int);
int native_gui_SendMessage(int,int,unsigned,unsigned);
static int metric(int i){return native_gui_messagebox_GetMainWinMetrics(i);}
static volatile native_gui_menu_item *first(volatile native_gui_menu_track *t)
{volatile native_gui_menu_item *p=t->menu;return menu_subkind((unsigned)p)==34?item(p->private36):p;}
FN(native_gui_menu_CheckBitmap)
T_GUI_Bitmap *native_gui_menu_CheckBitmap(const volatile native_gui_menu_item *p)
{
    if(p->flags&0x10000u)return p->state&8?p->image_a:p->image_b;
    if(!(p->state&8))return 0;
    unsigned address;
    if(p->flags&0x200u){
        address=p->state&3?0x209ad4cu:0x209acccu;
    }else address=p->state&3?0x209abd8u:0x209ab58u;
    if(p->state&0x80u)address+=64;
    return(T_GUI_Bitmap*)address;
}
FN(native_gui_menu_ArrowBitmap)
T_GUI_Bitmap *native_gui_menu_ArrowBitmap(const volatile native_gui_menu_item *p)
{
    unsigned address=p->state&3?0x209afecu:0x209af6cu;
    if(p->state&0x80u)address+=64;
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
    Rect r={t->left,add32(t->top,metric(15)),t->right,0};
    r.bottom=add32(r.top,(int)p->cached_width);
    if(native_gui_PtInRect(&r,x,y))return p;
    r.top=add32(r.top,(int)p->cached_width);
    p=menu_subkind((unsigned)p)==34?item(p->private36):p->next;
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
    volatile native_gui_menu_track *p=(volatile native_gui_menu_track*)native_gui_block_alloc(0x2292f38u);
    p->left=x;p->top=y;p->menu=item(menu);p->menu_bar=t->menu_bar;
    p->selected=0;p->window=t->window;p->flags=t->flags;p->next=0;p->previous=0;
    return native_gui_SendMessage(0,0xfb,0,(unsigned)p);
}
FN(native_gui_menu_NextPopup)
volatile native_gui_menu_item *native_gui_menu_NextPopup(volatile native_gui_menu_track *t,volatile native_gui_menu_item *p)
{
    volatile native_gui_menu_item *head=first(t);
    p=p&&p->next?p->next:head;
    while(p&&(p->flags&0x800u))p=p->next;
    if(!p){p=head;while(p&&(p->flags&0x800u))p=p->next;}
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
    do{p=native_gui_menu_PreviousNode(head,p);}while(p&&(p->flags&0x800u));
    if(!p){
        p=head;
        if(head&&head->next)while(p&&p->next)p=p->next;
        while(p&&(p->flags&0x800u))p=native_gui_menu_PreviousNode(head,p);
    }
    return p;
}
FN(native_gui_menu_ItemY)
int native_gui_menu_ItemY(volatile native_gui_menu_track *t,volatile native_gui_menu_item *target)
{
    volatile native_gui_menu_item *p=t->menu;int y=add32(t->top,metric(15));
    if(p==target)return y;
    y=add32(y,(int)p->cached_width);
    p=menu_subkind((unsigned)p)==34?item(p->private36):p->next;
    while(p&&p!=target){y=add32(y,(int)p->cached_width);p=p->next;}
    return p?y:0;
}
