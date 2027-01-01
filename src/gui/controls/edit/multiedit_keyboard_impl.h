/* SPDX-License-Identifier: Apache-2.0
 * Semantic C recovery of the original MultiEdit MSG_KEYDOWN block.
 * Included by the main procedure TU; this is not an additional ROM entry.
 * Valid state has measured, bounded character and wrap indices. */
#include "native_gui_multiedit_private.h"

static int key_advance(volatile NativeMultiEditState *s,int col)
{return ME_INDEX(s,ME_ADVANCES,col);}
static int key_boundary(volatile NativeMultiEditLine *line,int index)
{return ME_I(line,ME_BOUNDARIES+index*4);}
/* A deletion at either side of a wrap boundary can move the cursor
 * to the previous display row. The top-of-page and in-page paths each
 * test the current column and boundary before rereading the old height. */
static inline int key_erase_at_boundary(volatile NativeMultiEditState *s,
                                       volatile NativeMultiEditLine *line,int wrap)
{
    int col=ME_I(s,ME_COLUMN);
    int boundary=key_boundary(line,wrap);
    return col==boundary||col==sub32(boundary,1);
}
static int key_available(int window)
{
    volatile NativeMultiEditState *s=me_state(window);Rect r;
    native_gui_GetClientRect((unsigned)window,(unsigned*)&r);
    return sub32(sub32(sub32(r.right,r.left),sub32(ME_I(s,ME_LEFT),1)),ME_I(s,ME_RIGHT));
}
static volatile NativeMultiEditLine *key_current(volatile NativeMultiEditState *s,unsigned style,int *wrap)
{
    unsigned row=(unsigned)ME_I(s,ME_ROW);*wrap=0;
    if(style&ME_WRAP)native_gui_multiedit_PositionToLine(s,ME_I(s,ME_ROW),&row,wrap);
    return native_gui_multiedit_FindLine(s,row);
}
static void key_repaint(int window,const Rect *r)
{native_gui_HideCaret(window);native_gui_InvalidateRect((unsigned)window,r,1);}
/* Keep the rectangle address in a parameter before choosing NULL. The pinned
 * C33 compare/add/jreq sequence can otherwise let address arithmetic replace
 * the comparison flags. This boundary remains an ordinary C helper. */
__attribute__((noinline)) static void key_erase_invalidate(int window,const Rect *rect,int full)
{native_gui_InvalidateRect((unsigned)window,full?0:rect,1);}
static void key_show_position(int window,unsigned style)
{
    if(!(style&ME_READONLY)){
        native_gui_SetInstantPaint(1);native_gui_multiedit_UpdateCaret(window);native_gui_SetInstantPaint(0);
    }
}
static void key_move_finish(int window,volatile NativeMultiEditState *s,unsigned style,int repaint)
{
    if(repaint)key_repaint(window,0);else key_show_position(window,style);
    native_gui_multiedit_UpdateScrollbars(window,s,1);
    if(ME_I(s,ME_UNKNOWN1184))key_repaint(window,0);
}
static void key_visible(volatile NativeMultiEditState *s)
{ME_I(s,ME_VISIBLE)=add32(sub32(ME_I(s,ME_BOTTOM),ME_I(s,ME_TOP)),1);}
static void key_tail_bottom(volatile NativeMultiEditState *s)
{
    int bottom=add32(ME_I(s,ME_TOP),sub32(ME_I(s,ME_PAGE),1));
    int last=sub32(ME_I(s,ME_WRAPPED_LINES),1);
    ME_I(s,ME_BOTTOM)=bottom<=last?bottom:last;key_visible(s);
}
static void key_renumber(volatile NativeMultiEditLine *line,int delta)
{for(line=(volatile NativeMultiEditLine*)line->next;line;line=(volatile NativeMultiEditLine*)line->next)ME_I(line,ME_LINE_NUMBER)=add32(ME_I(line,ME_LINE_NUMBER),delta);}
static int key_quarter_left(int window,volatile NativeMultiEditState *s)
{
    volatile NativeMultiEditLine *line=native_gui_multiedit_FindLine(s,(unsigned)ME_I(s,ME_ROW));
    int result=native_gui_multiedit_ColumnAtX(window,line,sub32(key_advance(s,ME_I(s,ME_COLUMN)),key_available(window)/4));
    if(result==-1)return 0;
    line=native_gui_multiedit_FindLine(s,(unsigned)ME_I(s,ME_ROW));
    return native_gui_multiedit_ColumnAtX(window,line,sub32(key_advance(s,ME_I(s,ME_COLUMN)),key_available(window)/4));
}

int native_gui_multiedit_OnKeyDown(int window,unsigned style,unsigned key,unsigned modifiers)
{
    volatile NativeMultiEditState *s=me_state(window);
    if(!ME_U(s,ME_HEAD))return (int)native_gui_DefaultControlProc((unsigned)window,0x10,key,modifiers);
    Rect rect;native_gui_GetClientRect((unsigned)window,(unsigned*)&rect);
    rect.left=sub32(ME_I(s,ME_LEFT),1);
    int changed=0,wrap=0,repaint=0;
    volatile NativeMultiEditLine *line;
    switch(key){
    case 28: { /* Enter splits the physical line at the current character. */
        if(style&ME_READONLY)return 0;
        native_gui_multiedit_SetActiveCaret(window,1);
        int rows=ME_I(s,ME_LINES),limit=ME_I(s,ME_LIMIT);
        if(add32(rows,1)>100 || (limit>=0 && add32(add32(ME_I(s,ME_TEXT_LENGTH),rows),2)>limit)){
            me_notify(window,0x501);return 0;
        }
        ME_I(s,ME_TEXT_LENGTH)=add32(ME_I(s,ME_TEXT_LENGTH),1);
        line=key_current(s,style,&wrap);native_gui_multiedit_MeasureNodeCurrent(window,line);
        volatile unsigned char *split=0;
        if(ME_I(s,ME_COLUMN)<ME_I(s,ME_CHAR_COUNT))split=ME_TEXT(line)+ME_INDEX(s,ME_BYTE_POSITIONS,ME_I(s,ME_COLUMN));
        volatile NativeMultiEditLine *following=(volatile NativeMultiEditLine*)line->next;
        volatile NativeMultiEditLine *added=(volatile NativeMultiEditLine*)native_runtime_malloc(sizeof(NativeMultiEditLine));
        line->next=(NativeMultiEditLine*)added;
        if(!added){me_notify(window,0x501);ME_I(s,ME_TEXT_LENGTH)=sub32(ME_I(s,ME_TEXT_LENGTH),1);return 0;}
        ME_U(added,ME_LINE_PREV)=(unsigned)line;added->next=(NativeMultiEditLine*)following;
        if(following)ME_U(following,ME_LINE_PREV)=(unsigned)added;
        unsigned logical=(unsigned)ME_I(s,ME_ROW);
        if(style&ME_WRAP)native_gui_multiedit_PositionToLine(s,ME_I(s,ME_ROW),&logical,&wrap);
        ME_I(added,ME_LINE_NUMBER)=add32((int)logical,1);
        int bytes=0;
        if(split){bytes=(int)native_runtime_strlen((unsigned)split);native_runtime_memcpy((unsigned)ME_TEXT(added),(unsigned)split,(unsigned)bytes);bytes=(int)native_runtime_strlen((unsigned)split);}
        ME_I(added,ME_LINE_BYTES)=bytes;ME_TEXT(added)[bytes]=0;
        ME_I(line,ME_LINE_BYTES)=ME_INDEX(s,ME_BYTE_POSITIONS,ME_I(s,ME_COLUMN));ME_TEXT(line)[ME_I(line,ME_LINE_BYTES)]=0;
        key_renumber(added,1);
        if(style&ME_WRAP){
            if(ME_I(s,ME_COLUMN)!=key_boundary(line,wrap)||!wrap)ME_I(s,ME_ROW)=add32(ME_I(s,ME_ROW),1);
            ME_I(s,ME_WRAPPED_LINES)=sub32(ME_I(s,ME_WRAPPED_LINES),ME_I(line,ME_LINE_ROWS));
            native_gui_multiedit_BuildWraps(window,s,line);native_gui_multiedit_BuildWraps(window,s,added);
            native_gui_multiedit_MeasureNodeCurrent(window,added);
            ME_I(s,ME_LINES)=add32(ME_I(s,ME_LINES),1);
            ME_I(s,ME_WRAPPED_LINES)=add32(ME_I(s,ME_WRAPPED_LINES),add32(ME_I(line,ME_LINE_ROWS),ME_I(added,ME_LINE_ROWS)));
            ME_I(s,ME_COLUMN)=0;
            if(ME_I(s,ME_ROW)>ME_I(s,ME_BOTTOM)){
                ME_I(s,ME_BOTTOM)=ME_I(s,ME_ROW);
                if(ME_I(s,ME_ROW)>sub32(add32(ME_I(s,ME_TOP),ME_I(s,ME_PAGE)),1))ME_I(s,ME_TOP)=add32(sub32(ME_I(s,ME_ROW),ME_I(s,ME_PAGE)),1);
            }else{
                int count=sub32(ME_I(s,ME_WRAPPED_LINES),ME_I(s,ME_TOP));
                if(ME_I(s,ME_PAGE)<count)count=ME_I(s,ME_PAGE);
                ME_I(s,ME_BOTTOM)=sub32(add32(ME_I(s,ME_TOP),count),1);
            }
            key_visible(s);me_notify(window,0x300);key_repaint(window,&rect);
            native_gui_multiedit_UpdateScrollbars(window,s,1);
            if(ME_I(s,ME_UNKNOWN1184))native_gui_InvalidateRect((unsigned)window,&rect,1);
        }else{
            if(add32(sub32(ME_I(s,ME_ROW),ME_I(s,ME_TOP)),1)<ME_I(s,ME_PAGE)){
                int x=sub32(key_advance(s,ME_I(s,ME_COLUMN)),ME_I(s,ME_LEFT));
                if(x<=key_available(window))rect.top=add32(me_mul(sub32(sub32(ME_I(s,ME_ROW),ME_I(s,ME_TOP)),1),ME_I(s,ME_LINE_HEIGHT)),ME_I(s,ME_TOP_MARGIN));
            }
            ME_I(s,ME_COLUMN)=0;ME_I(s,ME_LEFT_COLUMN)=0;
            if(ME_I(s,ME_VISIBLE)<ME_I(s,ME_PAGE)){ME_I(s,ME_BOTTOM)=add32(ME_I(s,ME_BOTTOM),1);ME_I(s,ME_VISIBLE)=add32(ME_I(s,ME_VISIBLE),1);}
            else if(ME_I(s,ME_ROW)==ME_I(s,ME_BOTTOM)){ME_I(s,ME_TOP)=add32(ME_I(s,ME_TOP),1);ME_I(s,ME_BOTTOM)=add32(ME_I(s,ME_ROW),1);}
            ME_I(s,ME_ROW)=add32(ME_I(s,ME_ROW),1);
            line=native_gui_multiedit_FindLine(s,(unsigned)ME_I(s,ME_ROW));native_gui_multiedit_MeasureNodeCurrent(window,line);
            ME_I(s,ME_LINES)=add32(ME_I(s,ME_LINES),1);ME_I(s,ME_XSCROLL)=0;
            ME_I(s,ME_XSCROLL)=key_advance(s,ME_I(s,ME_LEFT_COLUMN));
            native_gui_HideCaret(window);native_gui_multiedit_UpdateScrollbars(window,s,1);
            native_gui_InvalidateRect((unsigned)window,&rect,1);me_notify(window,0x300);
            if(ME_I(s,ME_UNKNOWN1184))native_gui_InvalidateRect((unsigned)window,&rect,1);
        }
        return 0;
    }
    case 102: /* Home */
        if(!ME_I(s,ME_COLUMN))return 0;
        if(style&ME_WRAP){
            line=key_current(s,style,&wrap);(void)line;ME_I(s,ME_ROW)=sub32(ME_I(s,ME_ROW),wrap);
            if(ME_I(s,ME_ROW)<ME_I(s,ME_TOP)){
                ME_I(s,ME_TOP)=ME_I(s,ME_ROW);
                int count=sub32(ME_I(s,ME_WRAPPED_LINES),ME_I(s,ME_ROW));
                if(ME_I(s,ME_PAGE)<count)count=ME_I(s,ME_PAGE);
                ME_I(s,ME_VISIBLE)=count;ME_I(s,ME_BOTTOM)=sub32(add32(ME_I(s,ME_TOP),count),1);repaint=1;
            }
            native_gui_multiedit_SetColumnsFromX(window,ME_I(s,ME_ROW),0,0);
            key_move_finish(window,s,style,repaint);
        }else{
            ME_I(s,ME_COLUMN)=0;
            if(ME_I(s,ME_LEFT_COLUMN)){ME_I(s,ME_LEFT_COLUMN)=0;native_gui_InvalidateRect((unsigned)window,0,1);}
            ME_I(s,ME_XSCROLL)=0;native_gui_HideCaret(window);native_gui_multiedit_UpdateScrollbars(window,s,1);
            if(ME_I(s,ME_UNKNOWN1184))key_repaint(window,0);
        }
        return 0;
    case 107: /* End */
        line=key_current(s,style,&wrap);native_gui_multiedit_MeasureNodeCurrent(window,line);
        if(ME_I(s,ME_COLUMN)==ME_I(s,ME_CHAR_COUNT))return 0;
        if(style&ME_WRAP){
            ME_I(s,ME_COLUMN)=ME_I(s,ME_CHAR_COUNT);
            ME_I(s,ME_ROW)=add32(ME_I(s,ME_ROW),sub32(ME_I(line,ME_LINE_ROWS),add32(wrap,1)));
            if(ME_I(s,ME_ROW)>ME_I(s,ME_BOTTOM)){ME_I(s,ME_BOTTOM)=ME_I(s,ME_ROW);ME_I(s,ME_TOP)=add32(sub32(ME_I(s,ME_ROW),ME_I(s,ME_PAGE)),1);repaint=1;}
            int x=sub32(key_advance(s,ME_I(s,ME_COLUMN)),key_advance(s,key_boundary(line,sub32(ME_I(line,ME_LINE_ROWS),1))));
            native_gui_multiedit_SetColumnsFromX(window,ME_I(s,ME_ROW),0,x);key_move_finish(window,s,style,repaint);
        }else{
            int left=native_gui_multiedit_LeftColumnForEnd(window,line);ME_I(s,ME_COLUMN)=ME_I(s,ME_CHAR_COUNT);
            ME_I(s,ME_XSCROLL)=key_advance(s,ME_I(s,ME_LEFT_COLUMN));
            if(ME_I(s,ME_LEFT_COLUMN)!=left){ME_I(s,ME_LEFT_COLUMN)=left;ME_I(s,ME_XSCROLL)=key_advance(s,left);native_gui_InvalidateRect((unsigned)window,0,1);}
            native_gui_HideCaret(window);native_gui_multiedit_UpdateScrollbars(window,s,1);
            if(ME_I(s,ME_UNKNOWN1184))key_repaint(window,0);
        }
        return 0;
    case 105: { /* Left */
        if((style&0x2800u)==0x2800u)return 0;
        native_gui_multiedit_SetActiveCaret(window,(style&ME_READONLY)?0:1);
        line=key_current(s,style,&wrap);
        if(style&ME_WRAP){
            if(!ME_I(s,ME_COLUMN)&&!ME_I(s,ME_ROW))return 0;
            native_gui_multiedit_MeasureNodeCurrent(window,line);
            if(!ME_I(s,ME_COLUMN) || ME_I(s,ME_COLUMN)==key_boundary(line,wrap)){
                if(ME_I(s,ME_ROW)==ME_I(s,ME_TOP)){
                    ME_I(s,ME_TOP)=sub32(ME_I(s,ME_ROW),1);repaint=1;
                    if(ME_I(s,ME_BOTTOM)>=ME_I(s,ME_PAGE))ME_I(s,ME_BOTTOM)=sub32(ME_I(s,ME_BOTTOM),1);
                }
                ME_I(s,ME_ROW)=sub32(ME_I(s,ME_ROW),1);
            }
            if(!ME_I(s,ME_COLUMN)){
                volatile NativeMultiEditLine *prev=(volatile NativeMultiEditLine*)ME_U(line,ME_LINE_PREV);
                native_gui_multiedit_MeasureNodeCurrent(window,prev);ME_I(s,ME_COLUMN)=key_boundary(prev,ME_I(prev,ME_LINE_ROWS));
            }else ME_I(s,ME_COLUMN)=sub32(ME_I(s,ME_COLUMN),1);
            key_visible(s);key_move_finish(window,s,style,repaint);
        }else{
            if(!ME_I(s,ME_COLUMN)){
                volatile NativeMultiEditLine *prev=(volatile NativeMultiEditLine*)ME_U(line,ME_LINE_PREV);if(!prev)return 0;
                if(ME_I(s,ME_ROW)>0){
                    if(ME_I(s,ME_ROW)==ME_I(s,ME_TOP)){
                        ME_I(s,ME_TOP)=sub32(ME_I(s,ME_ROW),1);repaint=1;
                        if(ME_I(s,ME_BOTTOM)>=ME_I(s,ME_PAGE))ME_I(s,ME_BOTTOM)=sub32(ME_I(s,ME_BOTTOM),1);
                    }
                    ME_I(s,ME_ROW)=sub32(ME_I(s,ME_ROW),1);
                    native_gui_multiedit_MeasureNodeCurrent(window,native_gui_multiedit_FindLine(s,(unsigned)ME_I(s,ME_ROW)));
                    ME_I(s,ME_COLUMN)=ME_I(s,ME_CHAR_COUNT);
                    int left=native_gui_multiedit_LeftColumnForEnd(window,prev);
                    if(ME_I(s,ME_LEFT_COLUMN)!=left){ME_I(s,ME_LEFT_COLUMN)=left;repaint=1;}
                }
            }else if(ME_I(s,ME_COLUMN)==ME_I(s,ME_LEFT_COLUMN)){
                ME_I(s,ME_COLUMN)=sub32(ME_I(s,ME_COLUMN),1);ME_I(s,ME_LEFT_COLUMN)=key_quarter_left(window,s);repaint=1;
            }else ME_I(s,ME_COLUMN)=sub32(ME_I(s,ME_COLUMN),1);
            ME_I(s,ME_XSCROLL)=key_advance(s,ME_I(s,ME_LEFT_COLUMN));key_move_finish(window,s,style,repaint);
        }
        return 0;
    }
    case 106: { /* Right */
        if((style&0x2800u)==0x2800u)return 0;
        line=key_current(s,style,&wrap);volatile NativeMultiEditLine *next=(volatile NativeMultiEditLine*)line->next;
        if(style&ME_WRAP){
            if(!next&&ME_I(s,ME_COLUMN)==ME_I(s,ME_CHAR_COUNT))return 0;
            native_gui_multiedit_MeasureNodeCurrent(window,line);
            if(ME_I(s,ME_COLUMN)==ME_I(s,ME_CHAR_COUNT)){
                if(ME_I(s,ME_ROW)==ME_I(s,ME_BOTTOM)){repaint=1;ME_I(s,ME_TOP)=add32(ME_I(s,ME_TOP),1);ME_I(s,ME_BOTTOM)=add32(ME_I(s,ME_ROW),1);}
                native_gui_multiedit_MeasureNodeCurrent(window,next);ME_I(s,ME_ROW)=add32(ME_I(s,ME_ROW),1);ME_I(s,ME_COLUMN)=0;
            }else{
                int column=ME_I(s,ME_COLUMN),last=key_boundary(line,ME_I(line,ME_LINE_ROWS));
                if(column==key_boundary(line,add32(wrap,1))){
                    if(column<sub32(last,1)){
                        if(ME_I(s,ME_ROW)==ME_I(s,ME_BOTTOM)){repaint=1;ME_I(s,ME_TOP)=add32(ME_I(s,ME_TOP),1);ME_I(s,ME_BOTTOM)=add32(ME_I(s,ME_ROW),1);}
                        ME_I(s,ME_ROW)=add32(ME_I(s,ME_ROW),1);
                    }else if(column==sub32(last,1))ME_I(s,ME_ROW)=add32(ME_I(s,ME_ROW),1);
                }
                ME_I(s,ME_COLUMN)=add32(ME_I(s,ME_COLUMN),1);
            }
            key_visible(s);key_move_finish(window,s,style,repaint);
        }else{
            if(ME_I(s,ME_COLUMN)==ME_I(s,ME_CHAR_COUNT)){
                if(!next)return 0;
                if(ME_I(s,ME_ROW)==ME_I(s,ME_BOTTOM)){repaint=1;ME_I(s,ME_TOP)=add32(ME_I(s,ME_TOP),1);ME_I(s,ME_BOTTOM)=add32(ME_I(s,ME_ROW),1);}
                ME_I(s,ME_ROW)=add32(ME_I(s,ME_ROW),1);
                native_gui_multiedit_MeasureNodeCurrent(window,native_gui_multiedit_FindLine(s,(unsigned)ME_I(s,ME_ROW)));
                ME_I(s,ME_COLUMN)=0;if(ME_I(s,ME_LEFT_COLUMN)){ME_I(s,ME_LEFT_COLUMN)=0;repaint=1;}
            }else{
                int x=sub32(key_advance(s,ME_I(s,ME_COLUMN)),key_advance(s,ME_I(s,ME_LEFT_COLUMN)));
                if(x<key_available(window) && sub32(key_advance(s,add32(ME_I(s,ME_COLUMN),1)),key_advance(s,ME_I(s,ME_LEFT_COLUMN)))>key_available(window)){
                    repaint=1;ME_I(s,ME_COLUMN)=add32(ME_I(s,ME_COLUMN),1);ME_I(s,ME_LEFT_COLUMN)=key_quarter_left(window,s);
                    if(add32(key_available(window),key_advance(s,ME_I(s,ME_LEFT_COLUMN)))>ME_I(s,ME_EXTENT_WIDTH))ME_I(s,ME_LEFT_COLUMN)=native_gui_multiedit_LeftColumnForEnd(window,line);
                }else ME_I(s,ME_COLUMN)=add32(ME_I(s,ME_COLUMN),1);
            }
            ME_I(s,ME_XSCROLL)=key_advance(s,ME_I(s,ME_LEFT_COLUMN));key_move_finish(window,s,style,repaint);
        }
        return 0;
    }
    case 103: case 108: { /* Up and Down preserve the measured horizontal target. */
        int down=key==108,total=(style&ME_WRAP)?ME_I(s,ME_WRAPPED_LINES):ME_I(s,ME_LINES);
        if(down&&ME_I(s,ME_ROW)==sub32(total,1))return 0;
        native_gui_multiedit_SetActiveCaret(window,(style&ME_READONLY)?0:1);
        int old_left=key_advance(s,ME_I(s,ME_LEFT_COLUMN));int old_x=key_advance(s,ME_I(s,ME_COLUMN));
        line=key_current(s,style,&wrap);
        volatile NativeMultiEditLine *adjacent=down?(volatile NativeMultiEditLine*)line->next:(volatile NativeMultiEditLine*)ME_U(line,ME_LINE_PREV);
        if(style&ME_READONLY){
            if(down){if(ME_I(s,ME_BOTTOM)>=sub32(total,1))return 0;ME_I(s,ME_ROW)=ME_I(s,ME_BOTTOM);}
            else ME_I(s,ME_ROW)=ME_I(s,ME_TOP);
        }
        if(!down&&!ME_I(s,ME_ROW))return 0;
        if((!down&&ME_I(s,ME_ROW)==ME_I(s,ME_TOP))||(down&&ME_I(s,ME_ROW)==ME_I(s,ME_BOTTOM))){
            repaint=1;ME_I(s,ME_TOP)=add32(ME_I(s,ME_TOP),down?1:-1);
            if(!down&&(style&ME_WRAP)){
                int b=sub32(add32(ME_I(s,ME_TOP),ME_I(s,ME_PAGE)),1),last=sub32(ME_I(s,ME_WRAPPED_LINES),1);ME_I(s,ME_BOTTOM)=b<=last?b:last;
            }else ME_I(s,ME_BOTTOM)=add32(ME_I(s,ME_BOTTOM),down?1:-1);
        }
        ME_I(s,ME_ROW)=add32(ME_I(s,ME_ROW),down?1:-1);
        if(style&ME_WRAP){
            int x=sub32(key_advance(s,ME_I(s,ME_COLUMN)),key_advance(s,key_boundary(line,wrap)));
            native_gui_multiedit_SetColumnsFromX(window,ME_I(s,ME_ROW),old_left,x);
            if(!down)key_visible(s);
            if(repaint)key_repaint(window,0);else key_show_position(window,style);
            native_gui_multiedit_UpdateScrollbars(window,s,1);
            if(ME_I(s,ME_UNKNOWN1184)){
                if(down)native_gui_HideCaret(window);
                native_gui_InvalidateRect((unsigned)window,0,1);
            }
        }else{
            native_gui_multiedit_MeasureNodeCurrent(window,adjacent);
            if(old_left>ME_I(s,ME_EXTENT_WIDTH)){
                ME_I(s,ME_COLUMN)=ME_I(s,ME_CHAR_COUNT);ME_I(s,ME_LEFT_COLUMN)=native_gui_multiedit_LeftColumnForEnd(window,adjacent);repaint=1;
            }else{
                int col=native_gui_multiedit_ColumnAtX(window,adjacent,old_x);ME_I(s,ME_COLUMN)=col==-2?ME_I(s,ME_CHAR_COUNT):col;
                ME_I(s,ME_LEFT_COLUMN)=native_gui_multiedit_ColumnAtX(window,adjacent,old_left);
                if(old_left!=key_advance(s,ME_I(s,ME_LEFT_COLUMN)))repaint=1;
            }
            ME_I(s,ME_XSCROLL)=key_advance(s,ME_I(s,ME_LEFT_COLUMN));
            if(repaint)key_repaint(window,0);else if(down)key_show_position(window,style);else{
                native_gui_SetInstantPaint(1);
                native_gui_SetCaretPos(window,add32(sub32(key_advance(s,ME_I(s,ME_COLUMN)),key_advance(s,ME_I(s,ME_LEFT_COLUMN))),ME_I(s,ME_LEFT)),add32(me_mul(sub32(ME_I(s,ME_ROW),ME_I(s,ME_TOP)),ME_I(s,ME_LINE_HEIGHT)),ME_I(s,ME_TOP_MARGIN)));
                native_gui_SetInstantPaint(0);
            }
            native_gui_multiedit_UpdateScrollbars(window,s,1);
            if(ME_I(s,ME_UNKNOWN1184))native_gui_InvalidateRect((unsigned)window,0,1);
        }
        return 0;
    }
    case 110:ME_I(s,ME_FLAGS)^=8;break; /* Insert */
    case 104:case 109: { /* Page Up / Page Down */
        int down=key==109,page=ME_I(s,ME_PAGE),old_left=key_advance(s,ME_I(s,ME_LEFT_COLUMN));
        int x=key_advance(s,ME_I(s,ME_COLUMN));
        if(!down&&!ME_I(s,ME_TOP))return 0;
        if(style&ME_WRAP){
            if(down&&ME_I(s,ME_BOTTOM)==sub32(ME_I(s,ME_WRAPPED_LINES),1))return 0;
            line=key_current(s,style,&wrap);native_gui_multiedit_MeasureNodeCurrent(window,line);
            x=sub32(key_advance(s,ME_I(s,ME_COLUMN)),key_advance(s,key_boundary(line,wrap)));
        }else if(down&&ME_I(s,ME_BOTTOM)==sub32(ME_I(s,ME_LINES),1))return 0;
        if(!down){
            if(ME_I(s,ME_TOP)>sub32(page,1)){
                ME_I(s,ME_BOTTOM)=ME_I(s,ME_TOP);ME_I(s,ME_TOP)=sub32(add32(ME_I(s,ME_TOP),1),page);ME_I(s,ME_ROW)=sub32(add32(ME_I(s,ME_ROW),1),page);
            }else{
                ME_I(s,ME_ROW)=sub32(ME_I(s,ME_ROW),ME_I(s,ME_TOP));
                if(ME_I(s,ME_BOTTOM)>sub32(page,1))ME_I(s,ME_BOTTOM)=sub32(page,1);
                ME_I(s,ME_TOP)=0;
            }
        }else{
            int total=(style&ME_WRAP)?ME_I(s,ME_WRAPPED_LINES):ME_I(s,ME_LINES);
            if(sub32(total,ME_I(s,ME_BOTTOM))>sub32(page,1)){
                int top=ME_I(s,ME_BOTTOM);ME_I(s,ME_TOP)=top;ME_I(s,ME_ROW)=add32(sub32(ME_I(s,ME_ROW),1),page);ME_I(s,ME_BOTTOM)=add32(sub32(top,1),page);
            }else{
                ME_I(s,ME_BOTTOM)=sub32(total,1);int top=sub32(total,page);
                ME_I(s,ME_ROW)=add32(ME_I(s,ME_ROW),sub32(top,ME_I(s,ME_TOP)));ME_I(s,ME_TOP)=top;
            }
        }
        native_gui_multiedit_SetColumnsFromX(window,ME_I(s,ME_ROW),old_left,x);
        ME_I(s,ME_XSCROLL)=key_advance(s,ME_I(s,ME_LEFT_COLUMN));native_gui_multiedit_UpdateScrollbars(window,s,1);key_repaint(window,0);
        if(ME_I(s,ME_UNKNOWN1184))native_gui_InvalidateRect((unsigned)window,0,1);
        break;
    }
    case 14:case 111: { /* Both original table entries perform backward erase. */
        if(style&ME_READONLY)return 0;
        native_gui_multiedit_SetActiveCaret(window,1);native_gui_GetClientRect((unsigned)window,(unsigned*)&rect);
        line=key_current(s,style,&wrap);native_gui_multiedit_MeasureNodeCurrent(window,line);
        volatile NativeMultiEditLine *prev=(volatile NativeMultiEditLine*)ME_U(line,ME_LINE_PREV);
        if(!prev&&!ME_I(s,ME_COLUMN))return 0;
        if(style&ME_WRAP){
            native_gui_multiedit_erase.line_rows=ME_I(line,ME_LINE_ROWS);
            native_gui_multiedit_erase.total_rows=ME_I(s,ME_WRAPPED_LINES);
        }else native_gui_multiedit_erase.total_rows=ME_I(s,ME_LINES);
        if(!ME_I(s,ME_COLUMN)&&prev){
            if(style&ME_WRAP)ME_I(s,ME_WRAPPED_LINES)=sub32(ME_I(s,ME_WRAPPED_LINES),add32(ME_I(line,ME_LINE_ROWS),ME_I(prev,ME_LINE_ROWS)));
            if(style&ME_WRAP)ME_I(s,ME_TEXT_LENGTH)=sub32(ME_I(s,ME_TEXT_LENGTH),1);
            native_gui_multiedit_MeasureNodeCurrent(window,prev);
            if(!(style&ME_WRAP)){
                ME_I(s,ME_TEXT_LENGTH)=sub32(ME_I(s,ME_TEXT_LENGTH),1);
                if(ME_I(s,ME_EXTENT_WIDTH)<key_available(window)){
                    if(sub32(ME_I(s,ME_LINES),1)==ME_I(s,ME_BOTTOM)&&ME_I(s,ME_TOP))rect.bottom=add32(me_mul(add32(sub32(ME_I(s,ME_ROW),ME_I(s,ME_TOP)),1),ME_I(s,ME_LINE_HEIGHT)),ME_I(s,ME_TOP_MARGIN));
                    else rect.top=add32(me_mul(sub32(sub32(ME_I(s,ME_ROW),ME_I(s,ME_TOP)),1),ME_I(s,ME_LINE_HEIGHT)),ME_I(s,ME_TOP_MARGIN));
                }
            }
            int all=add32(ME_I(prev,ME_LINE_BYTES),ME_I(line,ME_LINE_BYTES));
            if(all<=1000){
                if(!(style&ME_WRAP))native_gui_multiedit_MeasureNodeCurrent(window,prev);
                ME_I(s,ME_COLUMN)=ME_I(s,ME_CHAR_COUNT);
                native_runtime_memcpy((unsigned)(ME_TEXT(prev)+ME_I(prev,ME_LINE_BYTES)),(unsigned)ME_TEXT(line),(unsigned)ME_I(line,ME_LINE_BYTES));
                ME_I(prev,ME_LINE_BYTES)=all;ME_TEXT(prev)[all]=0;
                prev->next=line->next;if(line->next)ME_U(line->next,ME_LINE_PREV)=(unsigned)prev;
                native_runtime_free((unsigned)line);line=prev;key_renumber(line,-1);
                int old_lines=ME_I(s,ME_LINES);ME_I(s,ME_LINES)=sub32(old_lines,1);
                if(style&ME_WRAP){
                    if(ME_I(s,ME_ROW)==ME_I(s,ME_TOP)){ME_I(s,ME_TOP)=sub32(ME_I(s,ME_ROW),1);repaint=1;}
                    native_gui_multiedit_BuildWraps(window,s,line);ME_I(s,ME_WRAPPED_LINES)=add32(ME_I(s,ME_WRAPPED_LINES),ME_I(line,ME_LINE_ROWS));key_tail_bottom(s);ME_I(s,ME_ROW)=sub32(ME_I(s,ME_ROW),1);
                }else{
                    if(ME_I(s,ME_TOP)==ME_I(s,ME_ROW)&&ME_I(s,ME_TOP)){
                        ME_I(s,ME_TOP)=sub32(ME_I(s,ME_TOP),1);
                        int b=sub32(ME_I(s,ME_BOTTOM),1);
                        if(ME_I(s,ME_BOTTOM)==ME_I(s,ME_LINES)){
                            b=sub32(add32(ME_I(s,ME_TOP),ME_I(s,ME_PAGE)),1);
                            if(b>sub32(old_lines,2))b=sub32(old_lines,2);
                        }
                        ME_I(s,ME_BOTTOM)=b;key_visible(s);
                    }else if(ME_I(s,ME_BOTTOM)==ME_I(s,ME_LINES)){
                        if(ME_I(s,ME_ROW)!=ME_I(s,ME_TOP)){
                            if(ME_I(s,ME_TOP))ME_I(s,ME_TOP)=sub32(ME_I(s,ME_TOP),1);
                            ME_I(s,ME_BOTTOM)=sub32(ME_I(s,ME_BOTTOM),1);key_visible(s);
                        }
                    }
                    ME_I(s,ME_ROW)=sub32(ME_I(s,ME_ROW),1);
                }
            }else if(ME_I(line,ME_LINE_BYTES)>0){
                if(!(style&ME_WRAP))native_gui_multiedit_MeasureNodeCurrent(window,prev);
                ME_I(s,ME_COLUMN)=ME_I(s,ME_CHAR_COUNT);int count=sub32(1000,ME_I(prev,ME_LINE_BYTES));
                if(native_gui_text_ByteBoundary((unsigned char*)ME_TEXT(line),count)==1)count=sub32(count,1);
                native_runtime_memcpy((unsigned)(ME_TEXT(prev)+ME_I(prev,ME_LINE_BYTES)),(unsigned)ME_TEXT(line),(unsigned)count);
                ME_I(prev,ME_LINE_BYTES)=add32(ME_I(prev,ME_LINE_BYTES),count);ME_TEXT(prev)[ME_I(prev,ME_LINE_BYTES)]=0;
                native_runtime_memcpy((unsigned)ME_TEXT(line),(unsigned)(ME_TEXT(line)+count),(unsigned)sub32(ME_I(line,ME_LINE_BYTES),count));
                ME_I(line,ME_LINE_BYTES)=sub32(ME_I(line,ME_LINE_BYTES),count);ME_TEXT(line)[ME_I(line,ME_LINE_BYTES)]=0;ME_I(s,ME_ROW)=sub32(ME_I(s,ME_ROW),1);
                if(style&ME_WRAP){
                    native_gui_multiedit_BuildWraps(window,s,line);native_gui_multiedit_BuildWraps(window,s,prev);
                    ME_I(s,ME_WRAPPED_LINES)=add32(ME_I(s,ME_WRAPPED_LINES),add32(ME_I(line,ME_LINE_ROWS),ME_I(prev,ME_LINE_ROWS)));
                }else line=prev;
            }
            if(style&ME_WRAP)rect.top=add32(me_mul(sub32(ME_I(s,ME_ROW),ME_I(s,ME_TOP)),ME_I(s,ME_LINE_HEIGHT)),ME_I(s,ME_TOP_MARGIN));
            else{
                int left=native_gui_multiedit_LeftColumnForEnd(window,line);
                if(ME_I(s,ME_COLUMN)>left)ME_I(s,ME_LEFT_COLUMN)=native_gui_multiedit_LeftColumnForEnd(window,line);
                else ME_I(s,ME_LEFT_COLUMN)=key_quarter_left(window,s);
                if(ME_I(s,ME_LEFT_COLUMN)==ME_I(s,ME_COLUMN)&&ME_I(s,ME_LEFT_COLUMN))ME_I(s,ME_LEFT_COLUMN)=key_quarter_left(window,s);
            }
        }else if(ME_I(s,ME_COLUMN)){
            if(style&ME_WRAP){native_gui_multiedit_BuildWraps(window,s,line);ME_I(s,ME_WRAPPED_LINES)=sub32(ME_I(s,ME_WRAPPED_LINES),ME_I(line,ME_LINE_ROWS));}
            int column=ME_I(s,ME_COLUMN),at=ME_INDEX(s,ME_BYTE_POSITIONS,column),n=sub32(at,ME_INDEX(s,ME_BYTE_POSITIONS,sub32(column,1)));
            ME_I(s,ME_TEXT_LENGTH)=sub32(ME_I(s,ME_TEXT_LENGTH),n);
            for(int pos=at;pos<ME_I(line,ME_LINE_BYTES);pos=add32(pos,1))ME_TEXT(line)[sub32(pos,n)]=ME_TEXT(line)[pos];
            ME_I(line,ME_LINE_BYTES)=sub32(ME_I(line,ME_LINE_BYTES),n);ME_I(s,ME_COLUMN)=sub32(column,1);ME_TEXT(line)[ME_I(line,ME_LINE_BYTES)]=0;
            if(style&ME_WRAP){
                rect.top=add32(me_mul(sub32(ME_I(s,ME_ROW),ME_I(s,ME_TOP)),ME_I(s,ME_LINE_HEIGHT)),ME_I(s,ME_TOP_MARGIN));
                int old_wrap=native_gui_multiedit_erase.line_rows;
                if(old_wrap==ME_I(line,ME_LINE_ROWS)){rect.left=sub32(ME_I(s,ME_LEFT),1);rect.bottom=add32(rect.top,me_mul(sub32(ME_I(line,ME_LINE_ROWS),wrap),ME_I(s,ME_LINE_HEIGHT)));}
                if(key_erase_at_boundary(s,line,wrap)){
                    int row=ME_I(s,ME_ROW);
                    if(row==ME_I(s,ME_TOP)&&native_gui_multiedit_erase.line_rows>1&&wrap){
                        int top=sub32(row,1);
                        ME_I(s,ME_TOP)=top;
                        ME_I(s,ME_ROW)=top;
                        repaint=1;
                    }
                }
                if(!repaint&&key_erase_at_boundary(s,line,wrap)&&
                   native_gui_multiedit_erase.line_rows>1&&wrap){
                    rect.top=sub32(rect.top,ME_I(s,ME_LINE_HEIGHT));
                    ME_I(s,ME_ROW)=sub32(ME_I(s,ME_ROW),1);
                }
                native_gui_multiedit_BuildWraps(window,s,line);ME_I(s,ME_WRAPPED_LINES)=add32(ME_I(s,ME_WRAPPED_LINES),ME_I(line,ME_LINE_ROWS));key_tail_bottom(s);
            }else if(ME_I(s,ME_LEFT_COLUMN)==ME_I(s,ME_COLUMN))ME_I(s,ME_LEFT_COLUMN)=key_quarter_left(window,s);
            else{
                rect.left=sub32(ME_I(s,ME_LEFT),1);rect.top=add32(me_mul(sub32(ME_I(s,ME_ROW),ME_I(s,ME_TOP)),ME_I(s,ME_LINE_HEIGHT)),ME_I(s,ME_TOP_MARGIN));rect.bottom=add32(rect.top,me_mul(2,ME_I(s,ME_LINE_HEIGHT)));
            }
        }else rect.left=rect.top=rect.right=rect.bottom=0;
        if(style&ME_WRAP){
            if(sub32(ME_I(s,ME_BOTTOM),ME_I(s,ME_TOP))<sub32(ME_I(s,ME_PAGE),1)&&ME_I(s,ME_TOP)){
                ME_I(s,ME_TOP)=sub32(ME_I(s,ME_TOP),1);rect.left=ME_I(s,ME_LEFT);rect.right=add32(key_available(window),ME_I(s,ME_LEFT));rect.top=ME_I(s,ME_TOP_MARGIN);rect.bottom=add32(me_mul(ME_I(s,ME_PAGE),ME_I(s,ME_LINE_HEIGHT)),ME_I(s,ME_TOP_MARGIN));key_visible(s);
            }
            native_gui_HideCaret(window);native_gui_multiedit_UpdateScrollbars(window,s,1);key_erase_invalidate(window,&rect,repaint);
            if(ME_I(s,ME_UNKNOWN1184)){native_gui_InvalidateRect((unsigned)window,0,1);native_gui_multiedit_UpdateScrollbars(window,s,1);}
            me_notify(window,0x300);return 0;
        }
        changed=1;ME_I(s,ME_XSCROLL)=key_advance(s,ME_I(s,ME_LEFT_COLUMN));native_gui_HideCaret(window);native_gui_InvalidateRect((unsigned)window,&rect,1);native_gui_multiedit_UpdateScrollbars(window,s,1);
        if(ME_I(s,ME_UNKNOWN1184))native_gui_InvalidateRect((unsigned)window,0,1);
        break;
    }
    default:break;
    }
    if(changed)me_notify(window,0x300);
    return 0;
}
