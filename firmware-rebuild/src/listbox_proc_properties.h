/* SPDX-License-Identifier: Apache-2.0 - ListBox message API, not instruction emulation. */
#ifndef LISTBOX_PROC_PROPERTIES_H
#define LISTBOX_PROC_PROPERTIES_H
#include "listbox_proc_items.h"
enum {LB_UNHANDLED,LB_DIRECT,LB_DEFAULT};
static unsigned lb_property_message(unsigned window,unsigned message,unsigned wp,unsigned lp,
                                     unsigned style,volatile lb_control *control,lb_rect client,int *action)
{
    volatile lb_state *state=control->state;volatile lb_item *item;
    *action=LB_DIRECT;
    switch(message){
    case 0xf180:case 0xf181:return (unsigned)lb_add_item(window,message,wp,lp,style,control,client);
    case 0xf182:return (unsigned)lb_delete_item(window,(int)wp,style,state);
    case 0xf184:
        native_gui_listbox_content_reset(state);state->horizontal_skip=0;
        native_gui_listbox_max_visible_text(state);lb_refresh_scroll(window,state);return 0;
    case 0xf185:
        item=native_gui_listbox_item_at(state,(int)lp);if(!item)return 0xffffffffu;
        if(wp==0xffffffffu)item->flags^=1u;else if(!wp)item->flags&=~1u;else item->flags|=1u;
        native_gui_listbox_update_scrollbar(window,state,1);
        native_gui_listbox_invalidate_item(window,state,(int)lp,0);*action=LB_DEFAULT;return 0;
    case 0xf186:case 0xf19e:return (unsigned)lb_set_current(window,(int)wp,style,state);
    case 0xf187:
        item=native_gui_listbox_item_at(state,(int)wp);return item?(item->flags&1u):0xffffffffu;
    case 0xf188:case 0xf19f:return state->count>0?(unsigned)state->current:0xffffffffu;
    case 0xf189:
        item=native_gui_listbox_item_at(state,(int)wp);if(!item)return 0xffffffffu;
        native_runtime_strcpy(lp,(unsigned)item->text);*action=LB_DEFAULT;return 0;
    case 0xf18a:
        item=native_gui_listbox_item_at(state,(int)wp);return item?native_runtime_strlen((unsigned)item->text):0xffffffffu;
    case 0xf18b:return (unsigned)state->count;
    case 0xf18e:return (unsigned)state->top;
    case 0xf18f:case 0xf1a2:
        if(!*(volatile signed char*)lp)return 0xffffffffu;
        return (unsigned)native_gui_listbox_find(state,(int)wp,(const unsigned char*)lp,message==0xf1a2);
    case 0xf190:{
        unsigned selected=0;item=state->items;
        while(item){if(item->flags&1u)++selected;item=item->next;}return selected;
    }
    case 0xf191:{
        int selected=0,index=0;item=state->items;
        while(item){
            if(item->flags&1u){
                if(lp){if(selected>=(int)wp)return wp;((volatile int*)lp)[selected]=index;}
                ++selected;
            }
            item=item->next;++index;
        }
        return (unsigned)selected;
    }
    case 0xf197:return (unsigned)lb_set_top(window,(int)wp,state);
    case 0xf198:{
        int index=(int)wp;
        if(!state->count || index>state->count)return 0xffffffffu;
        lb_rect rectangle;native_gui_GetClientRect(window,(unsigned*)&rectangle);
        volatile lb_rect *out=(volatile lb_rect*)lp;
        out->right=rectangle.right;out->left=rectangle.left;
        out->top=lb_times(lb_minus(index,state->top),state->item_height);
        out->bottom=lb_times(lb_plus(lb_minus(index,state->top),1),state->item_height);
        return 0;
    }
    case 0xf199:
        item=native_gui_listbox_item_at(state,(int)wp);if(!item)return 0xffffffffu;
        if(!(style&0x3000))return item->icon;
        if(!lp)return 0xffffffffu;
        {
            volatile lb_item_info *info=(volatile lb_item_info*)lp;
            info->check_mark=(item->flags&0x10u)?1:((item->flags&0x20u)?2:0);
            info->icon=(int)item->icon;return 0;
        }
    case 0xf19a:
        item=native_gui_listbox_item_at(state,(int)wp);if(!item)return 0xffffffffu;
        if(!(style&0x3000)){item->icon=lp;return 0;}
        if(!lp)return 0xffffffffu;
        {
            volatile lb_item_info *info=(volatile lb_item_info*)lp;
            item->flags&=0xffffff0fu;
            int check=info->check_mark;if(check==1)item->flags|=0x10u;else if(check==2)item->flags|=0x20u;
            item->icon=(style&0x2000)?(unsigned)info->icon:0;
            native_gui_listbox_invalidate_item(window,state,(int)wp,1);return 0;
        }
    case 0xf1a0:{
        int height=(unsigned short)lp;if(state->item_height==height)return 0;
        state->item_height=height;native_gui_listbox_metrics(state,style,client);
        lb_refresh_scroll(window,state);return 0;
    }
    case 0xf1a1:return (unsigned)state->item_height;
    case 0xf1aa:{
        item=native_gui_listbox_item_at(state,(int)wp);if(!item)return 0xffffffffu;
        int length=(int)native_runtime_strlen(lp);unsigned copy=native_gui_caption_alloc(length);
        if(!copy)return 0xfffffffeu;
        if(item->text)native_gui_caption_free((unsigned)item->text);
        if(length>0)native_runtime_strcpy(copy,lp);
        item->text=(unsigned char*)copy;
        native_gui_listbox_invalidate_item(window,state,(int)wp,1);*action=LB_DEFAULT;return 0;
    }
    case 0xf1ab:
        if(!(style&0x1000))return 0xffffffffu;
        item=native_gui_listbox_item_at(state,(int)wp);if(!item)return 0xffffffffu;
        return(item->flags&0x10u)?1u:((item->flags&0x20u)?2u:0u);
    case 0xf1ac:
        if(!(style&0x1000))return 0xffffffffu;
        item=native_gui_listbox_item_at(state,(int)wp);if(!item)return 0xffffffffu;
        item->flags&=0xffffff0fu;
        if(lp==1)item->flags|=0x10u;else if(lp==2)item->flags|=0x20u;
        native_gui_listbox_invalidate_item(window,state,(int)wp,1);return 0;
    case 0xf1ad:
        item=native_gui_listbox_item_at(state,(int)wp);return item?item->additional_data:0xffffffffu;
    case 0xf1ae:
        item=native_gui_listbox_item_at(state,(int)wp);if(!item)return 0xffffffffu;
        item->additional_data=lp;return 0;
    case 0xf1b1:
        if(style&0x2000){
            item=native_gui_listbox_item_at(state,(int)wp);
            /* Invalid item originally reaches a NULL+8 store. Valid indices
             * keep the original setter/default path; reject invalid objects
             * deterministically as an explicit input-domain correction. */
            if(!item)return 0xffffffffu;
            item->icon=lp;native_gui_listbox_invalidate_from(window,state,(int)wp,style);
            native_gui_listbox_update_scrollbar(window,state,1);
        }
        *action=LB_DEFAULT;return 0;
    case 0xf1b2:return 2;
    case 0xf1b3:
        if(style&0x20000){*action=LB_DEFAULT;return 0;}
        if(state->horizontal_skip){state->horizontal_skip=0;lb_refresh_scroll(window,state);return 0;}
        lb_notice(window,control,8);return 0;
    case 0xf1b4:
        state->background_bitmap=wp;lb_redraw(window);*action=LB_DEFAULT;return 0;
    default:*action=LB_UNHANDLED;return 0;
    }
}
#endif
