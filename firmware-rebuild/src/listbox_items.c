/* SPDX-License-Identifier: Apache-2.0
 * Actual ListBox pool and ordered-list policy. Native constructor creates
 * eight nodes. Pool helpers require capacity>=1 and a valid allocated extent;
 * malformed allocation extents are not represented as equivalent C objects.
 */
#include "native_listbox.h"
static int pooled(volatile lb_state *state,volatile lb_item *item)
{
    unsigned address=(unsigned)item;
    return address>=(unsigned)state->pool && address<=(unsigned)state->pool_last;
}
LB_FN(native_gui_listbox_pool_init)
int native_gui_listbox_pool_init(volatile lb_state *state,int capacity)
{
    state->current=0;state->items=0;
    lb_item *pool=(lb_item*)native_runtime_malloc((unsigned)capacity*20u);
    state->pool=pool;if(!pool)return 0;
    state->pool_capacity=capacity;
    state->pool_last=(lb_item*)((unsigned)pool+(unsigned)capacity*20u-20u);
    state->free_items=pool;
    volatile lb_item *item=pool;
    for(int i=0;i<capacity-1;++i){item->next=(lb_item*)(item+1);++item;}
    item->next=0;return 1;
}
LB_FN(native_gui_listbox_content_destroy)
void native_gui_listbox_content_destroy(volatile lb_state *state)
{
    volatile lb_item *item=state->items;
    while(item){
        native_gui_caption_free((unsigned)item->text);
        lb_item *next=item->next;
        if(!pooled(state,item))native_runtime_free((unsigned)item);
        item=next;
    }
    native_runtime_free((unsigned)state->pool);
}
LB_FN(native_gui_listbox_content_reset)
void native_gui_listbox_content_reset(volatile lb_state *state)
{
    state->count=0;state->top=0;state->current=0;
    volatile lb_item *item=state->items;
    while(item){
        native_gui_caption_free((unsigned)item->text);
        lb_item *next=item->next;
        if(!pooled(state,item))native_runtime_free((unsigned)item);
        item=next;
    }
    state->items=0;state->free_items=state->pool;item=state->pool;
    for(int i=0;i<state->pool_capacity-1;++i){item->next=(lb_item*)(item+1);++item;}
    item->next=0;
}
LB_FN(native_gui_listbox_item_allocate)
lb_item *native_gui_listbox_item_allocate(volatile lb_state *state)
{
    lb_item *item=state->free_items;
    if(item){state->free_items=((volatile lb_item*)item)->next;return item;}
    return (lb_item*)native_runtime_malloc(20);
}
LB_FN(native_gui_listbox_item_release)
void native_gui_listbox_item_release(volatile lb_state *state,volatile lb_item *item)
{
    if(!pooled(state,item)){native_runtime_free((unsigned)item);return;}
    item->next=state->free_items;state->free_items=(lb_item*)item;
}
LB_FN(native_gui_listbox_item_insert)
int native_gui_listbox_item_insert(unsigned style,volatile lb_state *state,volatile lb_item *item,int position)
{
    int index=0;item->next=0;volatile lb_item *previous=0,*at=state->items;
    if(at){
        if(style&2){
            if(native_runtime_strcmp((unsigned)item->text,(unsigned)at->text)>=0){
                while(at->next && native_runtime_strcmp((unsigned)item->text,(unsigned)((volatile lb_item*)at->next)->text)>0){at=at->next;++index;}
                previous=at;
            }
        }else if(position<0){
            while(at->next){at=at->next;++index;}previous=at;
        }else if(position>0){
            for(int n=1;n<position && at->next;++n){at=at->next;++index;}
            previous=at;
        }
    }
    if(previous){lb_item *next=previous->next;previous->next=(lb_item*)item;item->next=next;++index;}
    else{lb_item *next=state->items;state->items=(lb_item*)item;item->next=next;}
    state->count=(int)((unsigned)state->count+1u);return index;
}
LB_FN(native_gui_listbox_item_remove)
lb_item *native_gui_listbox_item_remove(volatile lb_state *state,volatile int *position)
{
    volatile lb_item *item=state->items,*previous=item;int index=0;
    if(!item)return 0;
    if(*position<0){while(item->next){previous=item;item=item->next;++index;}}
    else if(*position!=0 && item->next){
        do{previous=item;item=item->next;++index;if(!item->next)break;}while(*position!=index);
    }
    if(item==(volatile lb_item*)state->items){state->items=item->next;*position=0;}
    else{previous->next=item->next;*position=index;}
    return (lb_item*)item;
}
LB_FN(native_gui_listbox_item_at)
lb_item *native_gui_listbox_item_at(volatile lb_state *state,int position)
{
    volatile lb_item *item=state->items;int index=0;
    while(index<position && item){item=item->next;++index;}
    return (lb_item*)item;
}
LB_FN(native_gui_listbox_select)
int native_gui_listbox_select(unsigned style,volatile lb_state *state,int index)
{
    if(!state->count)return -1;
    volatile lb_item *item=native_gui_listbox_item_at(state,index);
    if(style&8){item->flags^=1u;return index;}
    int old=state->current;
    if(old!=index){
        volatile lb_item *previous=native_gui_listbox_item_at(state,old);
        previous->flags&=~1u;item->flags|=1u;return old;
    }
    item->flags|=1u;return -1;
}
