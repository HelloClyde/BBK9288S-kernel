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
    case BBK_MSG_LB_ADDSTRING:case BBK_MSG_LB_INSERTSTRING:return (unsigned)lb_add_item(window,message,wp,lp,style,control,client);
    case BBK_MSG_LB_DELETESTRING:return (unsigned)lb_delete_item(window,(int)wp,style,state);
    case BBK_MSG_LB_RESETCONTENT:
        native_gui_listbox_content_reset(state);state->horizontal_skip=0;
        native_gui_listbox_max_visible_text(state);lb_refresh_scroll(window,state);return 0;
    case BBK_MSG_LB_SETSEL:
        item=native_gui_listbox_item_at(state,(int)lp);if(!item)return 0xffffffffu;
        if(wp==0xffffffffu)item->flags^=NATIVE_LIST_SELECTED;else if(!wp)item->flags&=~(unsigned)NATIVE_LIST_SELECTED;else item->flags|=NATIVE_LIST_SELECTED;
        native_gui_listbox_update_scrollbar(window,state,1);
        native_gui_listbox_invalidate_item(window,state,(int)lp,0);*action=LB_DEFAULT;return 0;
    case BBK_MSG_LB_SETCURSEL:case BBK_MSG_LB_SETCARETINDEX:return (unsigned)lb_set_current(window,(int)wp,style,state);
    case BBK_MSG_LB_GETSEL:
        item=native_gui_listbox_item_at(state,(int)wp);return item?(item->flags&NATIVE_LIST_SELECTED):0xffffffffu;
    case BBK_MSG_LB_GETCURSEL:case BBK_MSG_LB_GETCARETINDEX:return state->count>0?(unsigned)state->current:0xffffffffu;
    case BBK_MSG_LB_GETTEXT:
        item=native_gui_listbox_item_at(state,(int)wp);if(!item)return 0xffffffffu;
        native_runtime_strcpy(lp,(unsigned)item->text);*action=LB_DEFAULT;return 0;
    case BBK_MSG_LB_GETTEXTLEN:
        item=native_gui_listbox_item_at(state,(int)wp);return item?native_runtime_strlen((unsigned)item->text):0xffffffffu;
    case BBK_MSG_LB_GETCOUNT:return (unsigned)state->count;
    case BBK_MSG_LB_GETTOPINDEX:return (unsigned)state->top;
    case BBK_MSG_LB_FINDSTRING:case BBK_MSG_LB_FINDSTRINGEXACT:
        if(!*(volatile signed char*)lp)return 0xffffffffu;
        return (unsigned)native_gui_listbox_find(state,(int)wp,(const unsigned char*)lp,message==BBK_MSG_LB_FINDSTRINGEXACT);
    case BBK_MSG_LB_GETSELCOUNT:{
        unsigned selected=0;item=state->items;
        while(item){if(item->flags&NATIVE_LIST_SELECTED)++selected;item=item->next;}return selected;
    }
    case BBK_MSG_LB_GETSELITEMS:{
        int selected=0,index=0;item=state->items;
        while(item){
            if(item->flags&NATIVE_LIST_SELECTED){
                if(lp){if(selected>=(int)wp)return wp;((volatile int*)lp)[selected]=index;}
                ++selected;
            }
            item=item->next;++index;
        }
        return (unsigned)selected;
    }
    case BBK_MSG_LB_SETTOPINDEX:return (unsigned)lb_set_top(window,(int)wp,state);
    case BBK_MSG_LB_GETITEMRECT:{
        int index=(int)wp;
        if(!state->count || index>state->count)return 0xffffffffu;
        lb_rect rectangle;native_gui_GetClientRect(window,(unsigned*)&rectangle);
        volatile lb_rect *out=(volatile lb_rect*)lp;
        out->right=rectangle.right;out->left=rectangle.left;
        out->top=lb_times(lb_minus(index,state->top),state->item_height);
        out->bottom=lb_times(lb_plus(lb_minus(index,state->top),1),state->item_height);
        return 0;
    }
    case BBK_MSG_LB_GETITEMDATA:
        item=native_gui_listbox_item_at(state,(int)wp);if(!item)return 0xffffffffu;
        if(!(style&(BBK_STY_LB_CHECKBOX|BBK_STY_LB_USEICON)))return item->data.value;
        if(!lp)return 0xffffffffu;
        {
            volatile lb_item_info *info=(volatile lb_item_info*)lp;
            info->check_mark=(item->flags&NATIVE_LIST_CHECKED)?BBK_FLAG_CM_CHECKED:((item->flags&NATIVE_LIST_PARTIAL)?BBK_FLAG_CM_PARTCHECKED:BBK_FLAG_CM_BLANK);
            info->icon=(int)item->data.image;return 0;
        }
    case BBK_MSG_LB_SETITEMDATA:
        item=native_gui_listbox_item_at(state,(int)wp);if(!item)return 0xffffffffu;
        if(!(style&(BBK_STY_LB_CHECKBOX|BBK_STY_LB_USEICON))){item->data.value=lp;return 0;}
        if(!lp)return 0xffffffffu;
        {
            volatile lb_item_info *info=(volatile lb_item_info*)lp;
            item->flags&=~(unsigned)NATIVE_LIST_CHECK_MASK;
            int check=info->check_mark;if(check==BBK_FLAG_CM_CHECKED)item->flags|=NATIVE_LIST_CHECKED;else if(check==BBK_FLAG_CM_PARTCHECKED)item->flags|=NATIVE_LIST_PARTIAL;
            item->data.image=(style&BBK_STY_LB_USEICON)?(unsigned char *)info->icon:0;
            native_gui_listbox_invalidate_item(window,state,(int)wp,1);return 0;
        }
    case BBK_MSG_LB_SETITEMHEIGHT:{
        int height=(unsigned short)lp;if(state->item_height==height)return 0;
        state->item_height=height;native_gui_listbox_metrics(state,style,client);
        lb_refresh_scroll(window,state);return 0;
    }
    case BBK_MSG_LB_GETITEMHEIGHT:return (unsigned)state->item_height;
    case BBK_MSG_LB_SETTEXT:{
        item=native_gui_listbox_item_at(state,(int)wp);if(!item)return 0xffffffffu;
        int length=(int)native_runtime_strlen(lp);unsigned copy=native_gui_caption_alloc(length);
        if(!copy)return 0xfffffffeu;
        if(item->text)native_gui_caption_free((unsigned)item->text);
        if(length>0)native_runtime_strcpy(copy,lp);
        item->text=(unsigned char*)copy;
        native_gui_listbox_invalidate_item(window,state,(int)wp,1);*action=LB_DEFAULT;return 0;
    }
    case BBK_MSG_LB_GETCHECKMARK:
        if(!(style&BBK_STY_LB_CHECKBOX))return 0xffffffffu;
        item=native_gui_listbox_item_at(state,(int)wp);if(!item)return 0xffffffffu;
        return(item->flags&NATIVE_LIST_CHECKED)?BBK_FLAG_CM_CHECKED:((item->flags&NATIVE_LIST_PARTIAL)?BBK_FLAG_CM_PARTCHECKED:BBK_FLAG_CM_BLANK);
    case BBK_MSG_LB_SETCHECKMARK:
        if(!(style&BBK_STY_LB_CHECKBOX))return 0xffffffffu;
        item=native_gui_listbox_item_at(state,(int)wp);if(!item)return 0xffffffffu;
        item->flags&=~(unsigned)NATIVE_LIST_CHECK_MASK;
        if(lp==BBK_FLAG_CM_CHECKED)item->flags|=NATIVE_LIST_CHECKED;else if(lp==BBK_FLAG_CM_PARTCHECKED)item->flags|=NATIVE_LIST_PARTIAL;
        native_gui_listbox_invalidate_item(window,state,(int)wp,1);return 0;
    case BBK_MSG_LB_GETITEMADDDATA:
        item=native_gui_listbox_item_at(state,(int)wp);return item?item->additional_data:0xffffffffu;
    case BBK_MSG_LB_SETITEMADDDATA:
        item=native_gui_listbox_item_at(state,(int)wp);if(!item)return 0xffffffffu;
        item->additional_data=lp;return 0;
    case BBK_MSG_LB_SETICON:
        if(style&BBK_STY_LB_USEICON){
            item=native_gui_listbox_item_at(state,(int)wp);
            /* Invalid item originally reaches a NULL+8 store. Valid indices
             * keep the original setter/default path; reject invalid objects
             * deterministically as an explicit input-domain correction. */
            if(!item)return 0xffffffffu;
            item->data.image=(unsigned char *)lp;native_gui_listbox_invalidate_from(window,state,(int)wp,style);
            native_gui_listbox_update_scrollbar(window,state,1);
        }
        *action=LB_DEFAULT;return 0;
    case BBK_MSG_LB_GETITEMINTERVAL:return 2;
    case BBK_MSG_LB_MOVETOLEFT:
        if(style&BBK_STY_LB_NOHSCROLL){*action=LB_DEFAULT;return 0;}
        if(state->horizontal_skip){state->horizontal_skip=0;lb_refresh_scroll(window,state);return 0;}
        lb_notice(window,control,BBK_SIG_LB_MOVETOLEFT);return 0;
    case BBK_MSG_LB_SETBACKGROUND:
        state->background_bitmap=(unsigned char *)wp;lb_redraw(window);*action=LB_DEFAULT;return 0;
    default:*action=LB_UNHANDLED;return 0;
    }
}
#endif
