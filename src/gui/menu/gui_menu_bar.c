/* SPDX-License-Identifier: Apache-2.0 - native menu-bar bounds and painting. */
#include "native_menu_bar_fields.h"
#include "native_window_fields.h"
#include "paint_abi.h"
#include "gui_menu_records.h"
#include "native_menu_query_protocol.h"
#include "native_gui_frames.h"
#include "native_gui_window_calls.h"
volatile DC *native_gui_GetDC(unsigned);
static int metric(int index){return native_gui_messagebox_GetMainWinMetrics(index);}
FN(native_gui_menu_NextBarIndex)
int native_gui_menu_NextBarIndex(unsigned menu,int index)
{
    volatile native_gui_menu_item *p=item(MWORD(menu,MENU_BAR_OFFSET(first)));int count=0;
    while(p){p=p->next;count=add32(count,1);}
    return index==sub32(count,1)?0:add32(index,1);
}
FN(native_gui_menu_PrevBarIndex)
int native_gui_menu_PrevBarIndex(unsigned menu,int index)
{
    volatile native_gui_menu_item *p=item(MWORD(menu,MENU_BAR_OFFSET(first)));int count=0;
    while(p){p=p->next;count=add32(count,1);}
    return index==0?sub32(count,1):sub32(index,1);
}
FN(native_gui_GetMenuBarItemRect)
int native_gui_GetMenuBarItemRect(int hwnd,int index,T_GUI_Rect *rect)
{
    unsigned w=native_gui_internal_CheckedMainWindow((unsigned)hwnd);if(!w)return 0;
    unsigned menu=MWORD(w,offsetof(struct NativeWindowFields,menu));if(!menu||menu_kind(menu)!=NATIVE_MENU_TAG||menu_subkind(menu)!=NATIVE_MENU_BAR)return 0;
    int left=sub32((int)MWORD(w,offsetof(struct NativeWindowFields,client.left)),(int)MWORD(w,offsetof(struct NativeWindowFields,outer.left)));left=add32(left,metric(9));
    int top=sub32((int)MWORD(w,offsetof(struct NativeWindowFields,client.top)),(int)MWORD(w,offsetof(struct NativeWindowFields,outer.top)));int height=metric(8);height=add32(height,metric(10));top=sub32(top,height);
    int spacing=metric(12),at=0;
    /* Original first owner-draw size is unwritten. Define that public domain
     * correction explicitly; its prior-stack behavior is only audited statically. */
    native_gui_menu_size size={0,0};
    for(volatile native_gui_menu_item *p=item(MWORD(menu,MENU_BAR_OFFSET(first)));p;p=p->next,at=add32(at,1)){
        native_gui_menu_BarItemSize(p,&size);
        if(at==index){rect->left=left;rect->top=top;rect->right=sub32(add32(left,size.width),1);rect->bottom=sub32(add32(top,height),1);return(int)(unsigned)p;}
        left=add32(add32(left,spacing),size.width);
    }
    return 0;
}
FN(native_gui_menu_BarRect)
int native_gui_menu_BarRect(unsigned hwnd,volatile native_gui_rectangle *rect)
{
    unsigned w=native_gui_internal_CheckedMainWindow(hwnd);if(!w)return 0;
    rect->left=sub32((int)MWORD(w,offsetof(struct NativeWindowFields,client.left)),(int)MWORD(w,offsetof(struct NativeWindowFields,outer.left)));
    int width=add32(sub32((int)MWORD(w,offsetof(struct NativeWindowFields,client.right)),(int)MWORD(w,offsetof(struct NativeWindowFields,client.left))),1);
    int height=metric(8);height=add32(height,(int)((unsigned)metric(10)*2u));
    rect->top=sub32((int)MWORD(w,offsetof(struct NativeWindowFields,client.top)),(int)MWORD(w,offsetof(struct NativeWindowFields,outer.top)));rect->top=sub32(rect->top,metric(8));rect->top=sub32(rect->top,(int)((unsigned)metric(10)*2u));
    rect->right=sub32(add32(rect->left,width),1);rect->bottom=sub32(add32(rect->top,height),1);return 1;
}
FN(native_gui_HiliteMenuBarItem)
unsigned native_gui_HiliteMenuBarItem(int hwnd,int index,unsigned flags)
{
    T_GUI_Rect rect;int selected=native_gui_GetMenuBarItemRect(hwnd,index,&rect);if(!selected)return 0;
    int half=metric(12)>>1;volatile DC *dc=native_gui_GetDC((unsigned)hwnd);
    Rect bounds={0,0,0,0};
    /* Main-window validity has just been checked; the original ignores this
     * second rectangle-helper result and assumes a stable normal window. */
    native_gui_menu_BarRect((unsigned)hwnd,&bounds);native_gui_ClipRectIntersect(dc,&bounds);
    if(flags==1){
        native_gui_Draw3DUpThinFrame((int)(unsigned)dc,sub32(rect.left,half),sub32(rect.top,3),add32(half,rect.right),sub32(rect.bottom,1),-1);
    }else if(flags==2){
        native_gui_menu_PaintItem((int)(unsigned)dc,item((unsigned)selected),add32(rect.left,1),add32(rect.top,1),sub32(sub32(rect.right,rect.left),1),sub32(sub32(rect.bottom,rect.top),1));
        volatile DC *actual=screen_if_zero(dc);
        int bits=native_gui_gal_output->bits_fn((struct T_GAL_GraphicContext*)actual->gc);
        if(bits==1)native_gui_Rectangle((int)(unsigned)dc,sub32(rect.left,half),sub32(rect.top,2),add32(half,rect.right),sub32(rect.bottom,2));
        else native_gui_Draw3DDownThinFrame((int)(unsigned)dc,sub32(rect.left,half),sub32(rect.top,2),add32(half,rect.right),sub32(rect.bottom,2),-1);
    }else if(!flags){
        native_gui_menu_PaintItem((int)(unsigned)dc,item((unsigned)selected),rect.left,rect.top,add32(sub32(rect.right,rect.left),4),add32(sub32(rect.bottom,rect.top),2));
    }
    native_gui_ReleaseDC(dc);return 1;
}
FN(native_gui_menu_BarHit)
int native_gui_menu_BarHit(unsigned hwnd,int x,int y)
{
    unsigned w=native_gui_internal_CheckedMainWindow(hwnd);if(!w)return -1;
    unsigned menu=MWORD(w,offsetof(struct NativeWindowFields,menu));if(!menu||menu_kind(menu)!=NATIVE_MENU_TAG||menu_subkind(menu)!=NATIVE_MENU_BAR)return -1;
    int left=(int)MWORD(w,offsetof(struct NativeWindowFields,outer.left));left=add32(left,metric(9));
    int top=(int)MWORD(w,offsetof(struct NativeWindowFields,client.top));top=sub32(top,metric(8));top=sub32(top,metric(10));
    int height=metric(8);height=add32(height,metric(10));int bottom=add32(top,height),spacing=metric(12),index=0;
    native_gui_menu_size size={0,0};
    for(volatile native_gui_menu_item *p=item(MWORD(menu,MENU_BAR_OFFSET(first)));p;p=p->next,index=add32(index,1)){
        native_gui_menu_BarItemSize(p,&size);Rect rect={left,top,add32(left,size.width),bottom};
        if(native_gui_PtInRect(&rect,x,y))return index;
        left=add32(add32(left,spacing),size.width);
    }
    return -1;
}
FN(native_gui_DrawMenuBar)
void native_gui_DrawMenuBar(int hwnd)
{
    unsigned w=native_gui_internal_CheckedMainWindow((unsigned)hwnd);if(!w||!MWORD(w,offsetof(struct NativeWindowFields,menu)))return;
    volatile DC *dc=native_gui_GetDC((unsigned)hwnd);
    native_gui_menu_Paint(w,(int)(unsigned)dc,0);native_gui_ReleaseDC(dc);
}
FN(native_gui_menu_ClearHilite)
void native_gui_menu_ClearHilite(volatile native_gui_menu_item *p)
{
    if(menu_subkind((unsigned)p)==NATIVE_MENU_POPUP)p=item(p->child);
    for(;p;p=p->next)if(p->state&QUERY_STA_FLAG_MN_HILITE)
        p->state&=~(unsigned)QUERY_STA_FLAG_MN_HILITE;
}
