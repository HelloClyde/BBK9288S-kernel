/* SPDX-License-Identifier: Apache-2.0 - TreeView message and selection policy. */
#include "native_gui_treeview.h"
static void notify(unsigned window,unsigned control,unsigned code)
{
    unsigned parent=native_gui_GetParent(window);
    native_gui_SendNotifyMessage((int)parent,0x120,RAW16(control+124)|(code<<16),window);
}
static void select_item(volatile TreeState *state,volatile TreeItem *item)
{
    state->selected->flags=state->selected->flags&~8u;
    item->flags=item->flags|8u;state->selected=(TreeItem*)item;
}
static void unfold_ancestors(unsigned address,unsigned item)
{
    unsigned parent=native_gui_tree_FindParent(address,item);
    while(parent){volatile TreeItem *p=(volatile TreeItem*)parent;p->flags=p->flags&~4u;parent=native_gui_tree_FindParent(address,parent);}
}
static void select_api(unsigned window,unsigned address,volatile TreeItem *item)
{
    volatile TreeState *state=(volatile TreeState*)address;
    select_item(state,item);unfold_ancestors(address,(unsigned)item);
    state->visible_count=native_gui_tree_CountVisible(address);state->max_width=native_gui_tree_Measure(address);
    native_gui_InvalidateRect(window,0,0);native_gui_tree_UpdateVScroll(window,address,1);native_gui_tree_UpdateHScroll(window,address,1);
}
static void invalidate_row(unsigned window,volatile TreeState *state,Rect *client,unsigned ordinal)
{
    client->top=(int)((ordinal-state->top_row-1)*state->row_height)+(int)W32((unsigned)client,4);
    if(state->style&0x400000)client->top=client->top+2;
    client->bottom=client->top+(int)state->row_height;
    native_gui_InvalidateRect(window,client,0);
}
static void invalidate_pair(unsigned window,volatile TreeState *state,const Rect *client,unsigned first,unsigned second)
{
    Rect row=*client;invalidate_row(window,state,&row,first);
    row=*client;invalidate_row(window,state,&row,second);
}
static void invalidate_all_v(unsigned window,unsigned address)
{native_gui_InvalidateRect(window,0,0);native_gui_tree_UpdateVScroll(window,address,1);}
/* Returns1 only for the original immediate-zero return paths. */
static int keyboard(unsigned window,unsigned key)
{
    Rect client;native_gui_GetClientRect(window,(unsigned*)&client);
    unsigned address=native_gui_GetWindowAdditionalData2((int)window);
    volatile TreeState *state=(volatile TreeState*)address;
    if((unsigned short)key<102||(unsigned short)key>109)return 1;
    volatile TreeItem *old=state->selected,*item;
    unsigned before,after,rows=state->rows;
    switch((unsigned short)key){
    case 106: /* right: expand, otherwise descend into the first child */
        before=native_gui_tree_ItemOrdinal(address,(unsigned)old);
        if(!old->child)return 1;
        if(old->flags&4){
            old->flags=old->flags&~4u;state->max_width=native_gui_tree_Measure(address);state->visible_count=native_gui_tree_CountVisible(address);
            client.top=(int)((before-state->top_row-1)*state->row_height)+client.top;
            if(state->style&0x400000)client.top=client.top+2;
            native_gui_InvalidateRect(window,&client,0);native_gui_tree_UpdateVScroll(window,address,1);native_gui_tree_UpdateHScroll(window,address,1);return 0;
        }
        item=old->child;select_item(state,item);after=native_gui_tree_ItemOrdinal(address,(unsigned)item);
        if((int)after>(int)(state->top_row+rows)){state->top_row=after-rows;invalidate_all_v(window,address);}
        else invalidate_pair(window,state,&client,after,before);
        return 0;
    case 105: /* left: collapse, otherwise select the parent */
        before=native_gui_tree_ItemOrdinal(address,(unsigned)old);
        if(!old)return 1;
        if(old->child&&!(old->flags&4)){
            old->flags=old->flags|4u;state->max_width=native_gui_tree_Measure(address);state->visible_count=native_gui_tree_CountVisible(address);
            client.top=(int)((before-state->top_row-1)*state->row_height)+client.top;
            if(state->style&0x400000)client.top=client.top+2;
            native_gui_InvalidateRect(window,&client,0);native_gui_tree_UpdateVScroll(window,address,1);native_gui_tree_UpdateHScroll(window,address,1);return 0;
        }
        item=(volatile TreeItem*)native_gui_tree_FindParent(address,(unsigned)old);if(!item)return 1;
        select_item(state,item);after=native_gui_tree_ItemOrdinal(address,(unsigned)item);
        if((int)after<=(int)state->top_row){state->top_row=after-1;invalidate_all_v(window,address);}
        else invalidate_pair(window,state,&client,after,before);
        return 0;
    case 103:case 108:
        before=native_gui_tree_ItemOrdinal(address,(unsigned)old);
        if((key==103&&(int)before<=1)||(key==108&&(int)before>=(int)state->visible_count))return 0;
        after=key==103?before-1:before+1;
        item=(volatile TreeItem*)native_gui_tree_FindByOrdinal(address,after);if(!item)return 0;
        select_item(state,item);
        if((int)after>(int)state->top_row&&(int)after<=(int)(state->top_row+rows))invalidate_pair(window,state,&client,after,before);
        else{
            if((int)after<=(int)state->top_row)state->top_row=after-1;
            else if((int)after>=(int)(state->top_row+rows))state->top_row=after-rows;
            invalidate_all_v(window,address);
        }
        return 0;
    case 109:
        before=native_gui_tree_ItemOrdinal(address,(unsigned)old);after=before+rows;
        if((int)after>(int)state->visible_count)after=state->visible_count;
        if((int)after<=(int)state->top_row)state->top_row=after-1;
        else if((int)after>(int)(state->top_row+rows*2))state->top_row=after-rows;
        else if((int)after>(int)(state->top_row+rows)){
            state->top_row=state->top_row+rows;if(state->top_row>state->visible_count-rows)state->top_row=state->visible_count-rows;
        }
        item=(volatile TreeItem*)native_gui_tree_FindByOrdinal(address,after);select_item(state,item);invalidate_all_v(window,address);return 0;
    case 104:
        before=native_gui_tree_ItemOrdinal(address,(unsigned)old);after=before-rows;if((int)after<=0)after=1;
        if((int)after<=(int)(state->top_row-rows))state->top_row=after-1;
        else if((int)after<=(int)state->top_row)state->top_row=state->top_row-rows;
        else if((int)after>(int)(state->top_row+rows))state->top_row=after-rows;
        item=(volatile TreeItem*)native_gui_tree_FindByOrdinal(address,after);select_item(state,item);invalidate_all_v(window,address);return 0;
    case 102:
        state->top_row=0;select_item(state,state->root);invalidate_all_v(window,address);return 0;
    default: /*107, end*/
        state->top_row=state->visible_count-rows;
        item=(volatile TreeItem*)native_gui_tree_FindByOrdinal(address,state->visible_count);select_item(state,item);invalidate_all_v(window,address);return 0;
    }
}
static int mouse_message(unsigned,unsigned,unsigned,unsigned,unsigned);
static int scroll_message(unsigned,unsigned,unsigned,unsigned,unsigned);
FN(native_gui_treeview_proc)
int native_gui_treeview_proc(int sdk_window,int sdk_message,unsigned wp,unsigned lp)
{
    unsigned window=(unsigned)sdk_window,message=(unsigned)sdk_message;
    unsigned control=native_gui_internal_ControlByKind(window);
    volatile TreeState *state;
    switch(message){
    case 0x60:{
        unsigned style=native_gui_GetWindowStyle(window);
        state=(volatile TreeState*)native_runtime_calloc(44,1);if(!state)return -2;
        native_gui_SetWindowAdditionalData2(sdk_window,(unsigned)state);
        if(!lp)return -1;
        if(!native_gui_tree_Init((unsigned)state,style,lp)){native_runtime_free((unsigned)state);return -1;}
        if(state->style&2){state->root->icon_fold=(unsigned)native_gui_messagebox_GetSmallSystemIcon(5);state->root->icon_unfold=(unsigned)native_gui_messagebox_GetSmallSystemIcon(6);}
        break;
    }
    case 0x26:{
        state=(volatile TreeState*)native_gui_GetWindowAdditionalData2(sdk_window);
        volatile Rect *client=(volatile Rect*)lp;
        state->rows=native_runtime_signed_divide((unsigned)(client->bottom-client->top+1),state->row_height);
        state->view_width=(unsigned)(client->right-client->left+1);break;
    }
    case 0x64:state=(volatile TreeState*)native_gui_GetWindowAdditionalData2(sdk_window);native_gui_tree_Destroy((unsigned)state);break;
    case 0xb1:{
        unsigned address=native_gui_GetWindowAdditionalData2(sdk_window);
        volatile DC *dc=native_gui_BeginPaint(window);native_gui_tree_Paint(window,(unsigned)dc,address,0);native_gui_EndPaint(window,dc);break;
    }
    case 0xf112:state=(volatile TreeState*)native_gui_GetWindowAdditionalData2(sdk_window);return(int)(unsigned)state->root;
    case 0xf114:{
        unsigned address=native_gui_GetWindowAdditionalData2(sdk_window);if(!lp)return -1;
        volatile TreeItem *item=(volatile TreeItem*)native_gui_tree_FindText(address,lp);if(!item)return -1;
        select_api(window,address,item);if(wp)*(volatile unsigned*)wp=(unsigned)item;return 0;
    }
    case 0xf117:{
        unsigned matches=0,address=native_gui_GetWindowAdditionalData2(sdk_window);if(!wp)return -1;
        unsigned item=native_gui_tree_FindID((unsigned)((volatile TreeState*)address)->root,0,lp,(unsigned)&matches);
        if(wp)*(volatile unsigned*)wp=item;
        if(!item||matches!=1)return -1;
        select_api(window,address,(volatile TreeItem*)item);return(int)matches;
    }
    case 0xf115:state=(volatile TreeState*)native_gui_GetWindowAdditionalData2(sdk_window);if(wp)*(volatile unsigned*)wp=(unsigned)state->selected;return 0;
    case 0xf116:{
        state=(volatile TreeState*)native_gui_GetWindowAdditionalData2(sdk_window);if(!lp)return -1;
        volatile TreeItem *item=state->selected;native_gui_caption_free((unsigned)item->text);
        item->text=(signed char*)native_gui_caption_alloc((int)native_runtime_strlen(lp));if(!item->text)return -2;
        native_runtime_strcpy((unsigned)item->text,lp);notify(window,control,1);return 0;
    }
    case 0xf113:{
        unsigned address=native_gui_GetWindowAdditionalData2(sdk_window);state=(volatile TreeState*)address;
        if(state->selected==state->root)break;
        volatile TreeItem *parent=(volatile TreeItem*)native_gui_tree_FindParent(address,(unsigned)state->selected);
        parent->flags=parent->flags|8u;native_gui_tree_DeleteItem(address,(unsigned)state->selected);state->selected=(TreeItem*)parent;
        native_gui_InvalidateRect(window,0,0);native_gui_tree_UpdateVScroll(window,address,1);native_gui_tree_UpdateHScroll(window,address,1);notify(window,control,2);break;
    }
    case 0xf110:case 0xf111:{
        if(!lp)return -1;unsigned address=native_gui_GetWindowAdditionalData2(sdk_window);state=(volatile TreeState*)address;
        const volatile TreeItemInput *input=(const volatile TreeItemInput*)lp;
        volatile TreeItem *item=(volatile TreeItem*)native_runtime_calloc(28,1);if(!item)return -2;
        item->text=(signed char*)native_gui_caption_alloc((int)native_runtime_strlen((unsigned)input->text));
        if(!item->text){native_runtime_free((unsigned)item);return -2;}
        native_runtime_strcpy((unsigned)item->text,(unsigned)input->text);item->id=input->id;
        if(state->style&2){item->icon_fold=input->icon_fold?input->icon_fold:(unsigned)native_gui_messagebox_GetSmallSystemIcon(5);item->icon_unfold=input->icon_unfold?input->icon_unfold:(unsigned)native_gui_messagebox_GetSmallSystemIcon(6);}
        else{item->icon_fold=0;item->icon_unfold=0;}
        native_gui_tree_InsertNode(address,wp,(unsigned)item);native_gui_tree_UpdateVScroll(window,address,1);native_gui_tree_UpdateHScroll(window,address,1);native_gui_InvalidateRect(window,0,0);return 0;
    }
    case 0x10:if(keyboard(window,wp))return 0;break;
    case 1:case 3:if(mouse_message(window,control,message,wp,lp))return 0;break;
    case 0x42:case 0x43:if(scroll_message(window,native_gui_GetWindowAdditionalData2(sdk_window),message,wp,lp))return 0;break;
    case 0x30:
        state=(volatile TreeState*)native_gui_GetWindowAdditionalData2(sdk_window);if(state->style&8)break;
        state->style=state->style|8u;native_gui_InvalidateRect(window,0,0);break;
    case 0x31:
        state=(volatile TreeState*)native_gui_GetWindowAdditionalData2(sdk_window);if(!(state->style&8))break;
        state->style=state->style&~8u;native_gui_InvalidateRect(window,0,0);break;
    case 0x132:case 0x133:case 0x134:return -1;
    default:break;
    }
    return native_gui_DefaultControlProc(sdk_window,sdk_message,wp,lp);
}
static void toggle_fold(unsigned address,volatile TreeItem *item)
{
    volatile TreeState *state=(volatile TreeState*)address;
    item->flags=item->flags^4u;state->max_width=native_gui_tree_Measure(address);state->visible_count=native_gui_tree_CountVisible(address);
}
static int mouse_message(unsigned window,unsigned control,unsigned message,unsigned wp,unsigned lp)
{
    (void)wp;int x=(short)lp,y=(int)lp>>16;
    unsigned address=native_gui_GetWindowAdditionalData2((int)window);
    volatile TreeState *state=(volatile TreeState*)address;
    unsigned ordinal=native_runtime_signed_divide((unsigned)y,state->row_height)+1+state->top_row;
    if((int)ordinal>(int)state->visible_count)return 0;
    volatile TreeItem *item=(volatile TreeItem*)native_gui_tree_FindByOrdinal(address,ordinal);if(!item)return 0;
    unsigned height=state->row_height,depth=native_gui_tree_Depth(address,(unsigned)item);
    int left=(int)(depth*height-state->x_offset+3);
    if(state->style&0x400000)left=left+2;
    unsigned length=native_runtime_strlen((unsigned)item->text),text_width=length*(unsigned)native_gui_GetSysCharWidth();
    int right=left+(int)height+(int)text_width+3;if(state->style&2)right=right+3+(int)height;
    if(message==3){
        left=left+(int)height;
        if(!item->child||x<left||x>right)return 0;
        toggle_fold(address,item);native_gui_tree_UpdateVScroll(window,address,1);native_gui_tree_UpdateHScroll(window,address,1);
        Rect client;native_gui_GetClientRect(window,(unsigned*)&client);
        client.top=client.top+(int)((ordinal-state->top_row-1)*state->row_height);if(state->style&0x400000)client.top=client.top+2;
        native_gui_InvalidateRect(window,&client,0);return 0;
    }
    if(x<left||x>right)return 0;
    Rect client;native_gui_GetClientRect(window,(unsigned*)&client);int original_top=client.top;
    if(x<=left+(int)height){
        if(item->child){
            unsigned contains=native_gui_tree_ItemOrdinalNode((unsigned)item,(unsigned)state->selected,0);
            if(contains)select_item(state,item);
            toggle_fold(address,item);
            client.top=original_top+(int)((ordinal-state->top_row-1)*state->row_height);if(state->style&0x400000)client.top=client.top+2;
            native_gui_InvalidateRect(window,&client,0);native_gui_tree_UpdateVScroll(window,address,1);native_gui_tree_UpdateHScroll(window,address,1);
        }
    }else{
        if(state->selected==item){notify(window,control,7);return 0;}
        unsigned old_ordinal=native_gui_tree_ItemOrdinal(address,(unsigned)state->selected);
        int old_row=(int)(old_ordinal-state->top_row-1);if(old_row<0)old_row=0;
        state->selected->flags=state->selected->flags&~8u;
        client.top=original_top+(int)((unsigned)old_row*state->row_height);if(state->style&0x400000)client.top=client.top+2;
        client.bottom=client.top+(int)state->row_height;native_gui_InvalidateRect(window,&client,0);
        state->selected=(TreeItem*)item;item->flags=item->flags|8u;
        client.top=original_top+(int)((ordinal-state->top_row-1)*state->row_height);if(state->style&0x400000)client.top=client.top+2;
        client.bottom=client.top+(int)state->row_height;native_gui_InvalidateRect(window,&client,0);
    }
    notify(window,control,7);return 0;
}
static int scroll_message(unsigned window,unsigned address,unsigned message,unsigned code,unsigned position)
{
    volatile TreeState *state=(volatile TreeState*)address;
    unsigned old=message==0x43?state->top_row:state->x_offset,next=old;int delta=0;
    if(message==0x43){
        unsigned page=state->rows;
        switch(code){
        case 1:if(old){next=old-1;delta=(int)state->row_height;}break;
        case 2:if(old+page<state->visible_count){next=old+1;delta=(int)(0u-state->row_height);}break;
        case 5:next=old>page?old-page:0;delta=(int)((old-next)*state->row_height);break;
        case 6:
            next=old+page;if(old+page*2>state->item_count)next=state->visible_count-page;
            delta=(int)((old-next)*state->row_height);if((int)next<0)return 1;break;
        case 10:
            next=state->visible_count-page;if(next>position)next=position;
            delta=(int)((old-next)*state->row_height);break;
        case 11:return 1;
        default:break;
        }
    }else{
        unsigned page=state->view_width;
        switch(code){
        case 3:
            if(old){unsigned step=(unsigned)native_gui_GetSysCharWidth();next=old-step;delta=native_gui_GetSysCharWidth();}break;
        case 4:
            if(old+page<state->max_width){unsigned step=(unsigned)native_gui_GetSysCharWidth();next=old+step;delta=(int)(0u-(unsigned)native_gui_GetSysCharWidth());}break;
        case 7:next=old>page?old-page:0;delta=(int)((old-next)*(unsigned)native_gui_GetSysCharWidth());break;
        case 8:
            next=old+page;if(old+page*2>state->max_width)next=state->max_width-page;
            delta=(int)((old-next)*(unsigned)native_gui_GetSysCharWidth());if((int)next<0)return 1;break;
        case 10:
            next=state->max_width-page;if(next>position)next=position;
            delta=(int)((old-next)*(unsigned)native_gui_GetSysCharWidth());break;
        default:break;
        }
    }
    if(!delta)return 0;
    volatile DC *dc=native_gui_GetClientDC(window);
    if(message==0x43)state->top_row=next;else state->x_offset=next;
    native_gui_tree_Paint(window,(unsigned)dc,address,1);native_gui_ReleaseDC(dc);
    native_gui_SetInstantPaint(1);
    if(message==0x43)native_gui_tree_UpdateVScroll(window,address,1);else native_gui_tree_UpdateHScroll(window,address,1);
    native_gui_SetInstantPaint(0);return 1;
}
