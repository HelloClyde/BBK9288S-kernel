/* SPDX-License-Identifier: Apache-2.0 - popup keyboard and pointer policy. */
#include "native_gui_menu_popup.h"
#include "native_gui_menu_support.h"
int native_gui_SendMessage(int,int,unsigned,unsigned);
int native_gui_SendNotifyMessage(int,int,unsigned,unsigned);
unsigned native_gui_backend_TrackMenuBar(unsigned,int);
void native_gui_SetInstantPaint(unsigned);
static volatile native_gui_menu_track *root(volatile native_gui_menu_track *t)
{while(t->previous)t=t->previous;return t;}
static volatile native_gui_menu_track *last(volatile native_gui_menu_track *t)
{while(t->next)t=t->next;return t;}
static void pop(volatile native_gui_menu_track *t)
{native_gui_SendMessage(0,0xfa,0,(unsigned)t);}
static void close_track(unsigned reason)
{native_gui_SendMessage(0,0xfc,0,reason);}
static void open_selected(volatile native_gui_menu_track *t,volatile native_gui_menu_item *p)
{int y=native_gui_menu_ItemY(t,p);native_gui_menu_OpenChild(t,p->private36,t->right,y);}
FN(native_gui_menu_EndTrack)
void native_gui_menu_EndTrack(volatile native_gui_menu_track *t)
{
    unsigned flags=t->flags,menu=(unsigned)t->menu;
    volatile native_gui_menu_track *head=root(t),*p=last(t);
    unsigned menu_bar=head->menu_bar,window=head->window;int index=head->bar_index;
    while(p){volatile native_gui_menu_track *prev=p->previous;pop(p);p=prev;}
    if(menu_bar&&index>=0)native_gui_HiliteMenuBarItem((int)window,index,0);
    if(flags&0x1000u)native_gui_DestroyMenu(menu);
}
FN(native_gui_menu_Key)
void native_gui_menu_Key(volatile native_gui_menu_track *t,int message,int key,unsigned parameter)
{
    (void)parameter;unsigned flags=t->flags,menu=(unsigned)t->menu;
    volatile native_gui_menu_track *head=root(t),*leaf=last(t),*previous=leaf->previous;
    volatile native_gui_menu_item *selected=leaf->selected;
    if(message==0x12){
        if(key==0x44||key==0x38||key==0x64){close_track(1);if(flags&0x1000u)native_gui_DestroyMenu(menu);}
        return;
    }
    if(message!=0x10)return;
    if(key==0x67||key==0x6c){
        volatile native_gui_menu_item *p=key==0x6c?native_gui_menu_NextPopup(leaf,selected):native_gui_menu_PrevPopup(leaf,selected);
        if(p==selected)return;
        if(selected)native_gui_menu_PaintSelected(leaf,selected,0);
        if(p){native_gui_menu_PaintSelected(leaf,p,1);leaf->selected=p;}
        return;
    }
    if(key==1){close_track(0);return;}
    if(key==0x1c){
        if(!selected||(selected->flags&0x800u)||(selected->state&3u))return;
        if(selected->private36){open_selected(leaf,selected);return;}
        if(menu_subkind((unsigned)selected)==34)return;
        unsigned window=t->window,id=selected->id;
        close_track(1);native_gui_SendNotifyMessage((int)window,flags&0x2000u?0x121:0x120,id,0);
        if(flags&0x1000u)native_gui_DestroyMenu(menu);
        return;
    }
    if(key==0x6a&&selected&&selected->private36){open_selected(leaf,selected);return;}
    if(key==0x69&&previous){pop(leaf);return;}
    if(key!=0xf&&key!=0x6a&&key!=0x69)return;
    if(!head->menu_bar)return;
    int index=key==0x69?native_gui_menu_PrevBarIndex(head->menu_bar,head->bar_index):native_gui_menu_NextBarIndex(head->menu_bar,head->bar_index);
    if(key==0xf&&index==0){native_gui_SendMessage(0,0x12,0x38,0);return;}
    if(index==head->bar_index)return;
    unsigned window=head->window;close_track(0);native_gui_backend_TrackMenuBar(window,index);
}
/* Preserve the original descendant-pop order before touching the hit menu. */
static volatile native_gui_menu_track *prune(volatile native_gui_menu_track *hit,volatile native_gui_menu_track *leaf)
{
    volatile native_gui_menu_track *stop=hit->next->next;
    if(stop){while(leaf!=stop){volatile native_gui_menu_track *prev=leaf->previous;pop(leaf);leaf=prev;}pop(leaf);leaf=hit->next;}
    if(leaf->selected){native_gui_menu_PaintSelected(leaf,leaf->selected,0);leaf->selected=0;}
    return leaf;
}
FN(native_gui_menu_MouseMove)
void native_gui_menu_MouseMove(volatile native_gui_menu_track *t,int x,int y)
{
    volatile native_gui_menu_track *head=root(t),*leaf=last(t),*hit=native_gui_menu_HitTrack(leaf,x,y);
    if(!hit){
        if(leaf->selected)native_gui_menu_PaintSelected(leaf,leaf->selected,0);
        if(head->menu_bar){int index=native_gui_menu_BarHit(head->window,x,y);
            if(index>=0&&index!=head->bar_index){unsigned window=head->window;close_track(0);native_gui_backend_TrackMenuBar(window,index);}}
        return;
    }
    volatile native_gui_menu_item *p=native_gui_menu_HitItem(hit,x,y);
    if(hit!=leaf)leaf=prune(hit,leaf);
    volatile native_gui_menu_item *old=hit->selected;
    if(!p||(p==old&&p->private36))return;
    if(old){if(hit!=leaf)pop(leaf);native_gui_menu_PaintSelected(hit,old,0);}
    hit->selected=p;
    if(menu_subkind((unsigned)p)==34)return;
    native_gui_menu_PaintSelected(hit,p,1);if(p->private36)open_selected(hit,p);
}
FN(native_gui_menu_MouseDown)
int native_gui_menu_MouseDown(volatile native_gui_menu_track *t,int message,int x,int y)
{
    (void)message;unsigned flags=t->flags,menu=(unsigned)t->menu;
    volatile native_gui_menu_track *head=root(t),*leaf=last(t),*hit=native_gui_menu_HitTrack(leaf,x,y);
    if(!hit){
        if(head->menu_bar&&native_gui_menu_BarHit(head->window,x,y)==head->bar_index)return 0;
        close_track(1);if(flags&0x1000u)native_gui_DestroyMenu(menu);return -1;
    }
    volatile native_gui_menu_item *p=native_gui_menu_HitItem(hit,x,y);
    if(hit!=leaf)leaf=prune(hit,leaf);
    volatile native_gui_menu_item *old=hit->selected;
    if(p==old)return 0;
    if(old){if(hit!=leaf)pop(leaf);native_gui_menu_PaintSelected(hit,old,0);}
    hit->selected=p;
    if(!p||menu_subkind((unsigned)p)==34)return 0;
    native_gui_menu_PaintSelected(hit,p,1);if(p->private36)open_selected(hit,p);return 0;
}
FN(native_gui_menu_MouseUp)
unsigned native_gui_menu_MouseUp(volatile native_gui_menu_track *t,int message,int x,int y)
{
    (void)message;volatile native_gui_menu_track *hit=native_gui_menu_HitTrack(last(t),x,y);
    if(!hit)return 0;
    volatile native_gui_menu_item *p=native_gui_menu_HitItem(hit,x,y);
    if(!p||(p->flags&0x800u)||(p->state&3u)||menu_subkind((unsigned)p)==34)return 0;
    if(p->private36)return p->private36;
    unsigned window=t->window,flags=t->flags,menu=(unsigned)t->menu,id=p->id;
    close_track(1);native_gui_SendNotifyMessage((int)window,flags&0x2000u?0x121:0x120,id,0);
    if(flags&0x1000u)native_gui_DestroyMenu(menu);return id;
}
FN(native_gui_desk_MenuDispatch)
unsigned native_gui_desk_MenuDispatch(unsigned handle,unsigned message,unsigned wp,unsigned lp)
{
    volatile native_gui_menu_track *t=(volatile native_gui_menu_track*)handle;
    switch(message){
    case 1:case 5:return native_gui_menu_MouseDown(t,(int)message,(int)wp,(int)lp)<0?1:0;
    case 2:case 6:native_gui_menu_MouseUp(t,(int)message,(int)wp,(int)lp);return 0;
    case 4:native_gui_menu_MouseMove(t,(int)wp,(int)lp);return 0;
    case 0x10:native_gui_menu_Key(t,(int)message,(int)wp,lp);return 0;
    case 0x170:native_gui_menu_LayoutPopup(t);return 0;
    case 0x160:native_gui_menu_PaintPopup(t);return 0;
    case 0x161:
        native_gui_SetInstantPaint(1);
        native_gui_PutSavedBoxOnScreen(t->left,t->top,add32(sub32(t->right,t->left),1),add32(sub32(t->bottom,t->top),1),t->saved);
        native_gui_SetInstantPaint(0);return 0;
    case 0xfa:
        native_runtime_free((unsigned)t->saved);
        if(t->window)native_gui_SendNotifyMessage((int)t->window,0xfa,(unsigned)t->menu,t->menu_bar);
        native_gui_block_free(0x2292f38u,handle);return 0;
    case 0xfc:native_gui_menu_EndTrack(t);return 0;
    default:return 1;
    }
}
