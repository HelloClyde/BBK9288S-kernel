/* SPDX-License-Identifier: Apache-2.0 - Tree connectors, labels and scrollbars. */
#include "native_gui_treeview.h"
FN(native_gui_tree_DrawItem)
void native_gui_tree_DrawItem(unsigned dc,unsigned address,int x,int y,unsigned item_address,unsigned previous_span,unsigned following_span)
{
    volatile TreeState *state=(volatile TreeState*)address;
    volatile TreeItem *item=(volatile TreeItem*)item_address;
    int height=(int)state->row_height,half=height>>1;
    native_gui_SetPenColor(dc,native_gui_GetSysPixelIndex(16));
    native_gui_SetBkColor(dc,native_gui_GetSysPixelIndex(15));
    if(item->child){
        native_gui_Rectangle((int)dc,x-4,y-4,x+4,y+4);
        native_gui_MoveTo((int)dc,x-2,y);native_gui_LineTo((int)dc,x+3,y);
        if(item->flags&BBK_FLAG_TVI_FOLD){native_gui_MoveTo((int)dc,x,y-2);native_gui_LineTo((int)dc,x,y+2);}
        native_gui_MoveTo((int)dc,x,y-half-(int)(state->row_height*previous_span));native_gui_LineTo((int)dc,x,y-4);
        native_gui_MoveTo((int)dc,x+4,y);native_gui_LineTo((int)dc,x+half+3,y);
        if(item->next){native_gui_MoveTo((int)dc,x,y+4);native_gui_LineTo((int)dc,x,y+half+(int)(state->row_height*following_span));}
    }else{
        native_gui_MoveTo((int)dc,x,y-half-(int)(state->row_height*previous_span));native_gui_LineTo((int)dc,x,y);
        native_gui_LineTo((int)dc,x+half+3,y);
        if(item->next){native_gui_MoveTo((int)dc,x,y);native_gui_LineTo((int)dc,x,y+half+(int)(state->row_height*following_span));}
    }
    x=x+half+3;
    if(state->style&BBK_STY_TV_WITHICON){
        unsigned icon;
        if(!(state->style&BBK_STY_TV_ICONFORSELECT)){
            if(!item->child||(item->flags&BBK_FLAG_TVI_FOLD))icon=item->icon_fold;
            else icon=item->icon_unfold;
        }else icon=item->flags&BBK_FLAG_TVI_SELECTED?item->icon_fold:item->icon_unfold;
        if(icon)native_gui_DrawIcon((int)dc,x,y-half,height,height,(int)icon);
        x=x+height+3;
    }
    if(item->flags&BBK_FLAG_TVI_SELECTED){
        native_gui_SetBrushColor(dc,native_gui_GetSysPixelIndex(1));
        native_gui_SetBkColor(dc,native_gui_GetSysPixelIndex(1));
        native_gui_SetTextColor(dc,native_gui_GetSysPixelIndex(15));
        native_gui_TextOutLen((int)dc,x,y-half,item->text,-1);
        if(state->style&BBK_STY_TV_FOCUS){
            unsigned length=native_runtime_strlen((unsigned)item->text);
            unsigned width=length*(unsigned)native_gui_GetSysCharWidth();
            native_gui_FocusRect((int)dc,x,y-half,x+(int)width-1,y+half-1);
        }
    }else{
        native_gui_SetBrushColor(dc,native_gui_GetSysPixelIndex(15));
        native_gui_SetBkColor(dc,native_gui_GetSysPixelIndex(15));
        native_gui_SetTextColor(dc,native_gui_GetSysPixelIndex(16));
        native_gui_TextOutLen((int)dc,x,y-half,item->text,-1);
    }
}
FN(native_gui_tree_PaintWalk)
void native_gui_tree_PaintWalk(unsigned dc,unsigned address,unsigned item_address,int origin_x,int origin_y,unsigned row,unsigned depth)
{
    volatile TreeState *state=(volatile TreeState*)address;
    volatile TreeItem *item=(volatile TreeItem*)item_address;
    native_gui_tree_paint_depth_work=depth;native_gui_tree_paint_ordinal_work=row;
    unsigned before=native_gui_tree_PreviousSpan(address,item_address);
    unsigned after=native_gui_tree_FollowingSpan(address,item_address);
    int x=origin_x+(int)(state->row_height*native_gui_tree_paint_depth_work);
    int y=origin_y+(int)(state->row_height*(native_gui_tree_paint_ordinal_work-state->top_row));
    native_gui_tree_DrawItem(dc,address,x,y,item_address,before,after);
    native_gui_tree_paint_ordinal_work=native_gui_tree_paint_ordinal_work+1;
    if(!(item->flags&BBK_FLAG_TVI_FOLD)){
        native_gui_tree_paint_depth_work=native_gui_tree_paint_depth_work+1;
        for(volatile TreeItem *child=item->child;child;child=child->next)
            native_gui_tree_PaintWalk(dc,address,(unsigned)child,origin_x,origin_y,native_gui_tree_paint_ordinal_work,native_gui_tree_paint_depth_work);
        native_gui_tree_paint_depth_work=native_gui_tree_paint_depth_work-1;
    }
}
FN(native_gui_tree_UpdateVScroll)
unsigned native_gui_tree_UpdateVScroll(unsigned window,unsigned address,unsigned repaint)
{
    volatile TreeState *state=(volatile TreeState*)address;
    if(state->rows>=state->visible_count&&!state->top_row){
        native_gui_SetScrollPos((int)window,2,0);native_gui_EnableScrollBar((int)window,2,0);
        return native_gui_ShowScrollBar((int)window,2,0);
    }
    /* cbSize and track are unconsumed because fMask selects exactly7. */
    T_GUI_ScrollInfo info;info.cbSize=0;info.fMask=7;info.nMin=0;info.nMax=(int)(state->visible_count-1);
    unsigned page=state->visible_count-state->top_row;if(page>state->rows)page=state->rows;
    info.nPage=page;info.nPos=(int)state->top_row;info.nTrackPos=0;
    native_gui_SetScrollInfo((int)window,2,&info,repaint);native_gui_EnableScrollBar((int)window,2,1);
    return native_gui_ShowScrollBar((int)window,2,1);
}
FN(native_gui_tree_UpdateHScroll)
unsigned native_gui_tree_UpdateHScroll(unsigned window,unsigned address,unsigned repaint)
{
    volatile TreeState *state=(volatile TreeState*)address;
    if(state->view_width>=state->max_width){
        native_gui_SetScrollPos((int)window,1,0);native_gui_ShowScrollBar((int)window,1,0);
        return native_gui_EnableScrollBar((int)window,1,0);
    }
    T_GUI_ScrollInfo info;info.cbSize=0;info.fMask=7;info.nMin=0;info.nMax=(int)(state->max_width-1);
    unsigned page=state->max_width-state->x_offset;if(page>state->view_width)page=state->view_width;
    info.nPage=page;info.nPos=(int)state->x_offset;info.nTrackPos=0;
    native_gui_SetScrollInfo((int)window,1,&info,repaint);native_gui_ShowScrollBar((int)window,1,1);
    return native_gui_EnableScrollBar((int)window,1,1);
}
FN(native_gui_tree_Paint)
void native_gui_tree_Paint(unsigned window,unsigned dc,unsigned address,unsigned immediate)
{
    volatile TreeState *state=(volatile TreeState*)address;
    Rect client;native_gui_GetClientRect(window,(unsigned*)&client);
    int x=client.left,y=client.top;
    if(state->style&BBK_WS_BORDER){x=x+2;y=y+2;}
    native_gui_SetBrushColor(dc,native_gui_GetSysPixelIndex(15));
    native_gui_FillBox((int)dc,client.left,client.top,client.right-client.left+1,client.bottom-client.top+1);
    unsigned half=state->row_height>>1;
    x=x-(int)state->x_offset+(int)half+3;y=y+(int)half;
    if(immediate)native_gui_SetInstantPaint(1);
    native_gui_tree_PaintWalk(dc,address,(unsigned)state->root,x,y,0,0);
    if(immediate)native_gui_SetInstantPaint(0);
}
