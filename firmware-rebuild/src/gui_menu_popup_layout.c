/* SPDX-License-Identifier: Apache-2.0 - native popup row layout and placement. */
#include "native_gui_menu_popup.h"
#include "native_gui_menu_support.h"
int native_gui_messagebox_GetMainWinMetrics(int);
static int metric(int i){return native_gui_messagebox_GetMainWinMetrics(i);}
FN(native_gui_menu_LayoutPopup)
void native_gui_menu_LayoutPopup(volatile native_gui_menu_track *t)
{
    volatile native_gui_menu_item *header=t->menu,*p;
    int summed=0,max_width=0,has_child=0,has_header=0;
    int row_height=metric(11),pad=metric(13),extra=metric(14),minimum=metric(19);
    t->right=t->left;t->bottom=add32(t->top,metric(15));
    /* Native owner-draw dimensions are retained inputs; the first text size
     * local is undefined on some unsupported flags. Define that local only. */
    T_GUI_Extent size={0,0};unsigned flags=header->flags;
    if(!(flags&0x100u)){
        if(flags&0x800u){header->cached_width=(unsigned)add32(metric(20),add32(pad,pad));if(minimum>0)max_width=minimum;}
        else if(flags&4){header->cached_width=(unsigned)add32(row_height,add32(pad,pad));if(header->image_a->wWidth>max_width)max_width=header->image_a->wWidth;}
        else if(menu_subkind((unsigned)header)!=34){
            native_gui_GetSysTabbedTextExtent(header->text,&size);
            if(header->flags&0x10000u)size.cx=add32(size.cx,header->image_a->wWidth);
            if(size.cx>max_width)max_width=size.cx;
            header->cached_width=(unsigned)add32(row_height,add32(pad,pad));
            summed=(int)header->cached_width;
        }
    }
    if(menu_subkind((unsigned)header)==34){p=item(header->private36);has_header=1;}
    else{t->bottom=add32(t->bottom,(int)header->cached_width);p=header->next;}
    for(;p;p=p->next){
        if(!(p->flags&0x100u)){
            int width;
            if(p->flags&0x800u){p->cached_width=(unsigned)add32(metric(20),add32(pad,pad));width=minimum;}
            else if(p->flags&4){p->cached_width=(unsigned)add32(row_height,add32(pad,pad));width=p->image_a->wWidth;}
            else{
                p->cached_width=(unsigned)add32(row_height,add32(pad,pad));native_gui_GetSysTabbedTextExtent(p->text,&size);
                /* Original uses the header's flag/image in this child path. */
                if(header->flags&0x10000u)size.cx=add32(size.cx,header->image_a->wWidth);
                width=size.cx;
            }
            if(width>max_width)max_width=width;
        }
        if(p->private36)has_child=1;
        t->bottom=add32(t->bottom,(int)p->cached_width);summed=add32(summed,(int)p->cached_width);
    }
    t->bottom=add32(t->bottom,metric(16));
    if(has_header)max_width=add32(max_width,extra);
    if(has_child)max_width=add32(max_width,extra);
    max_width=add32(max_width,metric(17));max_width=add32(max_width,metric(18));
    t->right=add32(t->right,max_width);
    int screen_width=*(volatile int*)0x2293120u,screen_height=*(volatile int*)0x2293124u;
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
