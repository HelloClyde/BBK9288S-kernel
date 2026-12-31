/* SPDX-License-Identifier: Apache-2.0 - ListBox string search/presentation. */
#include "native_listbox.h"
LB_FN(native_gui_listbox_find)
int native_gui_listbox_find(volatile lb_state *state,int start,const unsigned char *needle,unsigned exact)
{
    unsigned scratch=0;int length=(int)native_runtime_strlen((unsigned)needle);
    if(start>=(int)((unsigned)state->count-1u) || start<0)start=0;
    volatile lb_item *item=native_gui_listbox_item_at(state,start);
    while(item){
        int i=0;
        if(exact && length!=(int)native_runtime_strlen((unsigned)item->text)){
            item=item->next;++start;continue;
        }
        if(length<=(int)native_runtime_strlen((unsigned)item->text)){
            scratch=native_runtime_malloc((unsigned)length+1u);
            if(!scratch)return -2;
            for(;i<length;++i)((volatile unsigned char*)scratch)[i]=item->text[i];
            ((volatile unsigned char*)scratch)[i]=0;
            if(!native_runtime_strcmp((unsigned)needle,scratch)){
                native_runtime_free(scratch);return start;
            }
        }
        item=item->next;native_runtime_free(scratch);++start;
        /* Factory keeps the previous integer allocation address after free.
         * A shorter following candidate therefore calls custom free again;
         * preserve this observable order rather than silently normalizing it. */
    }
    return -1;
}
LB_FN(native_gui_listbox_max_visible_text)
int native_gui_listbox_max_visible_text(volatile lb_state *state)
{
    volatile lb_item *item=native_gui_listbox_item_at(state,state->top);
    int maximum=0,visited=0;
    if(maximum<state->visible){
        do{
            if(item){int length=(int)native_runtime_strlen((unsigned)item->text);if(length>maximum)maximum=length;item=item->next;}
            ++visited;
        }while(visited<state->visible);
    }
    state->max_visible_text_length=maximum;return maximum;
}
