/* SPDX-License-Identifier: Apache-2.0 - native popup row layout and placement. */
#include "native_gui_menu_popup.h"
#include "native_popup_drawing.h"
#include "native_gui_rectangles.h"
#include "native_gui_menu_support.h"
#include "native_gui_window_calls.h"
static int metric(int i){return native_gui_messagebox_GetMainWinMetrics(i);}
FN(native_gui_menu_LayoutPopup)
void native_gui_menu_LayoutPopup(volatile native_gui_menu_track *t)
{
    volatile native_gui_menu_item *header=t->menu,*p;
    int summed=0,max_width=0,has_child=0,has_header=0;
    int row_height=metric(DRAW_MWM_MENUITEMY),pad=metric(DRAW_MWM_INTERMENUITEMY),extra=metric(DRAW_MWM_MENUITEMOFFX),minimum=metric(DRAW_MWM_MENUITEMMINX);
    t->right=t->left;t->bottom=add32(t->top,metric(DRAW_MWM_MENUTOPMARGIN));
    /* Native owner-draw dimensions are retained inputs; the first text size
     * local is undefined on some unsupported flags. Define that local only. */
    T_GUI_Extent size={0,0};unsigned flags=header->flags;
    if(!(flags&DRAW_TYPE_FLAG_MN_OWNERDRAW)){
        if(flags&DRAW_TYPE_FLAG_MN_SEPARATOR){header->cached_width=(unsigned)add32(metric(DRAW_MWM_MENUSEPARATORY),add32(pad,pad));if(minimum>0)max_width=minimum;}
        else if(flags&DRAW_TYPE_FLAG_MN_BITMAP){header->cached_width=(unsigned)add32(row_height,add32(pad,pad));if(header->image_a->wWidth>max_width)max_width=header->image_a->wWidth;}
        else if(menu_subkind((unsigned)header)!=NATIVE_MENU_POPUP){
            native_gui_GetSysTabbedTextExtent(header->text,&size);
            if(header->flags&DRAW_TYPE_FLAG_MN_BMPSTRING)size.cx=add32(size.cx,header->image_a->wWidth);
            if(size.cx>max_width)max_width=size.cx;
            header->cached_width=(unsigned)add32(row_height,add32(pad,pad));
            summed=(int)header->cached_width;
        }
    }
    if(menu_subkind((unsigned)header)==NATIVE_MENU_POPUP){p=item(header->child);has_header=1;}
    else{t->bottom=add32(t->bottom,(int)header->cached_width);p=header->next;}
    for(;p;p=p->next){
        if(!(p->flags&DRAW_TYPE_FLAG_MN_OWNERDRAW)){
            int width;
            if(p->flags&DRAW_TYPE_FLAG_MN_SEPARATOR){p->cached_width=(unsigned)add32(metric(DRAW_MWM_MENUSEPARATORY),add32(pad,pad));width=minimum;}
            else if(p->flags&DRAW_TYPE_FLAG_MN_BITMAP){p->cached_width=(unsigned)add32(row_height,add32(pad,pad));width=p->image_a->wWidth;}
            else{
                p->cached_width=(unsigned)add32(row_height,add32(pad,pad));native_gui_GetSysTabbedTextExtent(p->text,&size);
                /* Original uses the header's flag/image in this child path. */
                /* The child also uses the header's image width here. */
                if(header->flags&DRAW_TYPE_FLAG_MN_BMPSTRING)size.cx=add32(size.cx,header->image_a->wWidth);
                width=size.cx;
            }
            if(width>max_width)max_width=width;
        }
        if(p->child)has_child=1;
        t->bottom=add32(t->bottom,(int)p->cached_width);summed=add32(summed,(int)p->cached_width);
    }
    t->bottom=add32(t->bottom,metric(DRAW_MWM_MENUBOTTOMMARGIN));
    if(has_header)max_width=add32(max_width,extra);
    if(has_child)max_width=add32(max_width,extra);
    max_width=add32(max_width,metric(DRAW_MWM_MENULEFTMARGIN));max_width=add32(max_width,metric(DRAW_MWM_MENURIGHTMARGIN));
    t->right=add32(t->right,max_width);
    int screen_width=native_gui_desktop_outer.right,screen_height=native_gui_desktop_outer.bottom;
    if(t->right>screen_width){
        int delta=t->previous?add32(sub32(t->previous->right,t->previous->left),max_width):sub32(t->right,screen_width);
        if(sub32(t->left,delta)<0){t->left=0;t->right=max_width;}
        else{t->left=sub32(t->left,delta);t->right=sub32(t->right,delta);}
    }
    if(t->bottom>screen_height){
        int delta=sub32(t->bottom,screen_height);
        if(sub32(t->top,delta)<0){t->top=0;t->bottom=summed;}
        else{t->top=sub32(t->top,delta);t->bottom=sub32(t->bottom,delta);}
    }
}
