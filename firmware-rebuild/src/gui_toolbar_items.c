/* SPDX-License-Identifier: Apache-2.0 - original Toolbar list and geometry. */
#include "native_gui_toolbar.h"
FN(native_gui_toolbar_HitTest)
unsigned native_gui_toolbar_HitTest(int x,int y,unsigned address)
{
    volatile ToolbarState *state=(volatile ToolbarState*)address;
    for(volatile ToolbarItem *item=state->first;item;item=item->next)
        if(native_gui_PtInRect(&item->bounds,x,y)&&item->type!=BBK_TYPE_BARITEM)return(unsigned)item;
    return 0;
}
FN(native_gui_toolbar_FindPressed)
unsigned native_gui_toolbar_FindPressed(unsigned address)
{
    volatile ToolbarState *state=(volatile ToolbarState*)address;
    for(volatile ToolbarItem *item=state->first;item;item=item->next)
        if((int)item->position==state->pressed)return(unsigned)item;
    return 0;
}
FN(native_gui_toolbar_SetEnabled)
void native_gui_toolbar_SetEnabled(unsigned address,unsigned id,unsigned draw_disabled)
{
    volatile ToolbarState *state=(volatile ToolbarState*)address;
    for(volatile ToolbarItem *item=state->first;item;item=item->next)
        if(item->id==id){item->draw_disabled=draw_disabled;return;}
}
FN(native_gui_toolbar_LayoutItem)
void native_gui_toolbar_LayoutItem(unsigned window,unsigned address,unsigned item_address)
{
    volatile ToolbarState *state=(volatile ToolbarState*)address;
    volatile ToolbarItem *item=(volatile ToolbarItem*)item_address;
    volatile DC *dc=native_gui_GetClientDC(window);
    int left=state->last?state->last->bounds.right:8;
    item->bounds.left=left;
    int width=state->width;
    if(item->type==BBK_TYPE_BARITEM)width=7;
    else if(item->type==BBK_TYPE_TEXTITEM){
        /* The original caller leaves height unconsumed when text is empty. */
        T_GUI_Extent extent;extent.cx=10;
        if(native_runtime_strlen((unsigned)item->caption))native_gui_GetTextExtent((int)dc,(const signed char*)item->caption,-1,&extent);
        width=extent.cx+4;
    }
    item->bounds.right=left+width;
    item->bounds.top=2;item->bounds.bottom=state->height+2;
    item->duplicate_left=left;item->duplicate_bottom=item->bounds.bottom;
    native_gui_ReleaseDC(dc);
}
