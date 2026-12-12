/* SPDX-License-Identifier: Apache-2.0 - complete recursive Tree item services. */
#include "native_gui_treeview.h"
FN(native_gui_tree_Init)
unsigned native_gui_tree_Init(unsigned address,unsigned style,unsigned input_address)
{
    volatile TreeState *state=(volatile TreeState*)address;
    const volatile TreeItemInput *input=(const volatile TreeItemInput*)input_address;
    state->style=style;
    volatile TreeItem *root=(volatile TreeItem*)native_runtime_calloc(28,1);
    if(!root)return 0;
    root->text=(signed char*)native_gui_caption_alloc((int)native_runtime_strlen((unsigned)input->text));
    if(!root->text){native_runtime_free((unsigned)root);return 0;}
    native_runtime_strcpy((unsigned)root->text,(unsigned)input->text);
    root->id=input->id;root->flags=9;root->next=0;root->child=0;
    state->row_height=(unsigned)native_gui_GetSysCharHeight();
    state->visible_count=1;state->item_count=1;state->root=(TreeItem*)root;state->selected=(TreeItem*)root;
    state->top_row=0;state->x_offset=0;
    unsigned width=native_runtime_strlen((unsigned)root->text)*(unsigned)native_gui_GetSysCharWidth()+3+state->row_height;
    state->max_width=width;
    if(state->style&2)state->max_width=width+3+state->row_height;
    if(state->style&0x400000)state->max_width=state->max_width+4;
    return 1;
}
FN(native_gui_tree_FindParentNode)
unsigned native_gui_tree_FindParentNode(unsigned address,unsigned target)
{
    volatile TreeItem *node=(volatile TreeItem*)address,*child=node->child;
    while(child){
        if((unsigned)child==target)break;
        unsigned parent=native_gui_tree_FindParentNode((unsigned)child,target);
        if(parent)return parent;
        child=child->next;
    }
    return(unsigned)child==target?address:0;
}
FN(native_gui_tree_FindParent)
unsigned native_gui_tree_FindParent(unsigned address,unsigned target)
{
    volatile TreeState *state=(volatile TreeState*)address;
    if((unsigned)state->root==target||!target)return 0;
    return native_gui_tree_FindParentNode((unsigned)state->root,target);
}
FN(native_gui_tree_FindPrevious)
unsigned native_gui_tree_FindPrevious(unsigned state,unsigned target)
{
    volatile TreeItem *parent=(volatile TreeItem*)native_gui_tree_FindParent(state,target);
    if(!parent||(unsigned)parent->child==target)return 0;
    volatile TreeItem *item=parent->child;
    while(item->next&&(unsigned)item->next!=target)item=item->next;
    return(unsigned)item->next==target?(unsigned)item:0;
}
FN(native_gui_tree_CountVisibleNode)
unsigned native_gui_tree_CountVisibleNode(unsigned address,unsigned count)
{
    volatile TreeItem *node=(volatile TreeItem*)address;
    native_gui_tree_count_work=count+1;
    if(!(node->flags&4))for(volatile TreeItem *child=node->child;child;child=child->next)
        native_gui_tree_CountVisibleNode((unsigned)child,native_gui_tree_count_work);
    return native_gui_tree_count_work;
}
FN(native_gui_tree_CountVisible)
unsigned native_gui_tree_CountVisible(unsigned address)
{
    volatile TreeState *state=(volatile TreeState*)address;
    return state->root?native_gui_tree_CountVisibleNode((unsigned)state->root,0):0;
}
FN(native_gui_tree_DepthNode)
unsigned native_gui_tree_DepthNode(unsigned address,unsigned target,unsigned depth)
{
    volatile TreeItem *node=(volatile TreeItem*)address;
    native_gui_tree_depth_work=depth;
    if(address==target)return depth;
    unsigned found=0;volatile TreeItem *child=node->child;
    native_gui_tree_depth_work=native_gui_tree_depth_work+1;
    while(child){
        found=native_gui_tree_DepthNode((unsigned)child,target,native_gui_tree_depth_work);
        if(found)break;
        child=child->next;
    }
    native_gui_tree_depth_work=native_gui_tree_depth_work-1;
    return found;
}
FN(native_gui_tree_Depth)
unsigned native_gui_tree_Depth(unsigned address,unsigned target)
{
    volatile TreeState *state=(volatile TreeState*)address;
    if(!target||(unsigned)state->root==target)return 0;
    return native_gui_tree_DepthNode((unsigned)state->root,target,0);
}
FN(native_gui_tree_MeasureNode)
unsigned native_gui_tree_MeasureNode(unsigned address,unsigned item_address,unsigned width)
{
    volatile TreeState *state=(volatile TreeState*)address;
    volatile TreeItem *item=(volatile TreeItem*)item_address;
    unsigned height=state->row_height;native_gui_tree_max_width_work=width;
    unsigned depth=native_gui_tree_Depth(address,item_address);
    unsigned bytes=native_runtime_strlen((unsigned)item->text);
    unsigned candidate=depth*height+6+height+bytes*(unsigned)native_gui_GetSysCharWidth();
    if(state->style&2)candidate=candidate+3+height;
    if(state->style&0x400000)candidate=candidate+4;
    if((int)native_gui_tree_max_width_work<(int)candidate)native_gui_tree_max_width_work=candidate;
    if(!(item->flags&4))for(volatile TreeItem *child=item->child;child;child=child->next)
        native_gui_tree_MeasureNode(address,(unsigned)child,native_gui_tree_max_width_work);
    return native_gui_tree_max_width_work;
}
FN(native_gui_tree_Measure)
unsigned native_gui_tree_Measure(unsigned address)
{
    volatile TreeState *state=(volatile TreeState*)address;
    return native_gui_tree_MeasureNode(address,(unsigned)state->root,0);
}
FN(native_gui_tree_FreeNode)
void native_gui_tree_FreeNode(unsigned address,unsigned item_address)
{
    volatile TreeState *state=(volatile TreeState*)address;
    volatile TreeItem *item=(volatile TreeItem*)item_address;
    if(!item)return;
    volatile TreeItem *child=item->child;
    while(child){volatile TreeItem *next=child->next;native_gui_tree_FreeNode(address,(unsigned)child);child=next;}
    native_gui_caption_free((unsigned)item->text);native_runtime_free((unsigned)item);
    state->item_count=state->item_count-1;
}
FN(native_gui_tree_DeleteItem)
void native_gui_tree_DeleteItem(unsigned address,unsigned item_address)
{
    volatile TreeState *state=(volatile TreeState*)address;
    volatile TreeItem *item=(volatile TreeItem*)item_address;
    if(!item)return;
    if(item==state->root){
        state->root=0;state->selected=0;state->visible_count=1;state->max_width=1;state->x_offset=0;state->top_row=0;
        native_gui_tree_FreeNode(address,item_address);return;
    }
    volatile TreeItem *parent=(volatile TreeItem*)native_gui_tree_FindParent(address,item_address);
    state->selected=(TreeItem*)parent;
    if(parent->child==item)parent->child=item->next;
    else{
        volatile TreeItem *previous=parent->child;
        while(previous&&previous->next!=item)previous=previous->next;
        previous->next=item->next;
    }
    native_gui_tree_FreeNode(address,item_address);
    state->max_width=native_gui_tree_Measure(address);state->visible_count=native_gui_tree_CountVisible(address);
}
FN(native_gui_tree_Destroy)
void native_gui_tree_Destroy(unsigned address)
{
    volatile TreeState *state=(volatile TreeState*)address;
    native_gui_tree_DeleteItem(address,(unsigned)state->root);native_runtime_free(address);
}
FN(native_gui_tree_FindTextNode)
unsigned native_gui_tree_FindTextNode(unsigned address,unsigned text)
{
    volatile TreeItem *item=(volatile TreeItem*)address;
    if(native_runtime_strcmp((unsigned)item->text,text)==0)return address;
    unsigned answer=0;
    for(volatile TreeItem *child=item->child;child;child=child->next){
        answer=native_gui_tree_FindTextNode((unsigned)child,text);if(answer)break;
    }
    return answer;
}
FN(native_gui_tree_FindText)
unsigned native_gui_tree_FindText(unsigned address,unsigned text)
{
    volatile TreeState *state=(volatile TreeState*)address;
    return state->root?native_gui_tree_FindTextNode((unsigned)state->root,text):0;
}
FN(native_gui_tree_FindID)
unsigned native_gui_tree_FindID(unsigned address,unsigned found,unsigned id,unsigned count_address)
{
    volatile TreeItem *item=(volatile TreeItem*)address;volatile unsigned *count=(volatile unsigned*)count_address;
    if(item){
        if(item->id==id){*count=*count+1;found=address;}
        found=native_gui_tree_FindID((unsigned)item->child,found,id,count_address);
        found=native_gui_tree_FindID((unsigned)item->next,found,id,count_address);
    }
    return *count==1?found:0;
}
FN(native_gui_tree_CountBranch)
unsigned native_gui_tree_CountBranch(unsigned state,unsigned address,unsigned count)
{
    volatile TreeItem *item=(volatile TreeItem*)address;
    native_gui_tree_ordinal_work=count+1;
    if(!(item->flags&4))for(volatile TreeItem *child=item->child;child;child=child->next)
        native_gui_tree_CountBranch(state,(unsigned)child,native_gui_tree_ordinal_work);
    return native_gui_tree_ordinal_work;
}
FN(native_gui_tree_PreviousSpan)
unsigned native_gui_tree_PreviousSpan(unsigned state,unsigned target)
{
    unsigned previous=native_gui_tree_FindPrevious(state,target);
    return previous?native_gui_tree_CountBranch(state,previous,0)-1:0;
}
FN(native_gui_tree_FollowingSpan)
unsigned native_gui_tree_FollowingSpan(unsigned state,unsigned address)
{
    volatile TreeItem *item=(volatile TreeItem*)address;
    return item&&item->next?native_gui_tree_CountBranch(state,address,0)-1:0;
}
FN(native_gui_tree_InsertNode)
void native_gui_tree_InsertNode(unsigned address,unsigned parent_address,unsigned item_address)
{
    volatile TreeState *state=(volatile TreeState*)address;
    volatile TreeItem *parent=(volatile TreeItem*)parent_address,*item=(volatile TreeItem*)item_address;
    if(!item)return;
    item->next=0;item->child=0;
    if(!parent)parent=state->selected;
    if(!parent->child)parent->child=(TreeItem*)item;
    else if(state->style&16){
        volatile TreeItem *node=parent->child,*previous=0;
        while(native_runtime_strcmp((unsigned)item->text,(unsigned)node->text)>0&&node->next){previous=node;node=node->next;}
        if(native_runtime_strcmp((unsigned)item->text,(unsigned)node->text)>0)node->next=(TreeItem*)item;
        else{
            if(!previous)parent->child=(TreeItem*)item;else previous->next=(TreeItem*)item;
            item->next=(TreeItem*)node;
        }
    }else{
        volatile TreeItem *node=parent->child;while(node->next)node=node->next;node->next=(TreeItem*)item;
    }
    state->item_count=state->item_count+1;state->visible_count=state->visible_count+1;
    unsigned depth=native_gui_tree_Depth(address,item_address),height=state->row_height;
    unsigned bytes=native_runtime_strlen((unsigned)item->text);
    unsigned candidate=bytes*(unsigned)native_gui_GetSysCharWidth()+6+height+depth*height;
    if(state->style&2)candidate=candidate+3+height;
    if(state->style&0x400000)candidate=candidate+4;
    if((int)state->max_width<(int)candidate)state->max_width=candidate;
}
