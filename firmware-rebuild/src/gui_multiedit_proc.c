/* SPDX-License-Identifier: Apache-2.0 - complete stock MultiEdit message policy. */
#include "native_builtin_control_classes.h"
#include "native_control_notify.h"
#include "native_gui_multiedit_private.h"
#include "native_edit_control_protocol.h"

static int mapped_axis(volatile DC *dc,int value,unsigned axis)
{
    if(dc==&native_gui_screen_dc)return value;
    if(!ME_I(dc,BBK_DC_AT(map_mode)))return add32(value,ME_I(dc,BBK_DC_AT(bounds.left)+axis));
    int product=me_mul(sub32(value,ME_I(dc,BBK_DC_AT(logical_x)+axis)),ME_I(dc,BBK_DC_AT(viewport_width)+axis));
    return add32(add32(me_div(product,ME_I(dc,BBK_DC_AT(logical_width)+axis)),ME_I(dc,BBK_DC_AT(bounds.left)+axis)),ME_I(dc,BBK_DC_AT(viewport_x)+axis));
}
static int create_record(int window,unsigned style)
{
    volatile NativeMultiEditState *state=(volatile NativeMultiEditState*)native_runtime_malloc(sizeof(NativeMultiEditState));
    if(!state)return -1;
    ME_I(state,ME_LINE_HEIGHT)=native_gui_GetSysCharHeight();
    if(style&ME_BASELINES)ME_I(state,ME_LINE_HEIGHT)=add32(ME_I(state,ME_LINE_HEIGHT),2);
    if(!(style&ME_READONLY)){
        if(!native_gui_CreateCaret(window,0,1,ME_I(state,ME_LINE_HEIGHT))){native_runtime_free((unsigned)state);return -1;}
        native_gui_SetCaretBlinkTime(window,300);
    }
    ME_I(state,ME_FLAGS)=0;ME_I(state,ME_TEXT_LENGTH)=0;
    ME_I(state,ME_LIMIT)=100000;ME_I(state,ME_LINE_LIMIT)=1000;
    ME_I(state,ME_ROW)=0;ME_I(state,ME_COLUMN)=0;
    ME_I(state,ME_XSCROLL)=0;ME_I(state,ME_LEFT_COLUMN)=0;
    ME_I(state,ME_PAGE)=0;ME_I(state,ME_VISIBLE)=0;
    ME_I(state,ME_TOP)=0;ME_I(state,ME_BOTTOM)=0;
    ME_U(state,ME_BYTE_POSITIONS)=native_runtime_malloc(4004);
    if(!ME_U(state,ME_BYTE_POSITIONS)){native_runtime_free((unsigned)state);return -1;}
    ME_U(state,ME_ADVANCES)=native_runtime_malloc(4004);
    if(!ME_U(state,ME_ADVANCES)){native_runtime_free(ME_U(state,ME_BYTE_POSITIONS));native_runtime_free((unsigned)state);return -1;}
    ME_U(state,ME_FONT)=0;
    ME_I(state,ME_SEL_LEFT)=-1;ME_I(state,ME_SEL_RIGHT)=-1;
    ME_I(state,ME_SEL_TOP)=-1;ME_I(state,ME_SEL_BOTTOM)=-1;
    ME_I(state,ME_DRAW_LEFT)=-1;ME_I(state,ME_DRAW_TOP)=-1;
    ME_I(state,ME_DRAW_RIGHT)=-1;ME_I(state,ME_DRAW_BOTTOM)=-1;
    ME_I(state,ME_FULL_PAINT)=1;ME_I(state,ME_PASSWORD)=42;
    ME_I(state,ME_LEFT)=1;ME_I(state,ME_TOP_MARGIN)=1;
    ME_I(state,ME_RIGHT)=1;ME_I(state,ME_BOTTOM_MARGIN)=1;
    native_gui_multiedit_SetText(window,state,(const unsigned char*)native_gui_GetWindowCaption((unsigned)window),style);
    ME_I(state,ME_CARET_X)=0;ME_I(state,ME_CARET_Y)=0;ME_I(state,ME_UNKNOWN96)=0;
    ME_I(state,ME_BUFFER_CAPACITY)=1024;*((volatile u8*)state+ME_BUFFER)=0;
    native_runtime_memset(ME_U(state,ME_BYTE_POSITIONS),0,4000);
    native_runtime_memset(ME_U(state,ME_ADVANCES),0,4000);
    ME_I(state,ME_CHAR_COUNT)=0;ME_I(state,ME_ANCHOR_COLUMN)=0;
    ME_I(state,ME_SAVED_TOP)=0;ME_I(state,ME_SAVED_BOTTOM)=0;
    ME_I(state,ME_ANCHOR_ROW)=0;ME_I(state,ME_ANCHOR_ACTIVE)=0;
    ME_I(state,ME_UNKNOWN1184)=0;ME_I(state,ME_WRAPPED_LINES)=0;
    volatile DC *provided=native_gui_GetDC((unsigned)window);
    volatile DC *dc=provided?provided:&native_gui_screen_dc;
    int x=ME_I(state,ME_LEFT),y=1;
    if(style&0x400000u)x=add32(x,native_gui_messagebox_GetMainWinMetrics(BBK_MWM_BORDER));
    x=mapped_axis(dc,x,0);y=mapped_axis(dc,y,4);(void)y;
    ME_I(state,ME_LEFT)=add32(ME_I(state,ME_LEFT),(4-((unsigned)x&3u))&3u);
    native_gui_ReleaseDC(provided);
    native_gui_SetWindowAdditionalData2(window,(unsigned)state);
    return ME_U(state,ME_HEAD)?0:-1;
}
static void destroy_record(int window)
{
    volatile NativeMultiEditState *state=me_state(window);
    native_gui_DestroyCaret(window);native_gui_multiedit_FreeLines(state);
    native_runtime_free(ME_U(state,ME_BYTE_POSITIONS));native_runtime_free(ME_U(state,ME_ADVANCES));
    ME_U(state,ME_BYTE_POSITIONS)=0;ME_U(state,ME_ADVANCES)=0;
    native_runtime_free((unsigned)state);
}
static void draw_selection_snapshot(volatile NativeMultiEditState *state)
{
    ME_I(state,ME_DRAW_LEFT)=ME_I(state,ME_SEL_LEFT);
    ME_I(state,ME_DRAW_RIGHT)=ME_I(state,ME_SEL_RIGHT);
    ME_I(state,ME_DRAW_TOP)=ME_I(state,ME_SEL_TOP);
    ME_I(state,ME_DRAW_BOTTOM)=ME_I(state,ME_SEL_BOTTOM);
}
static void paint_record(int window,unsigned style)
{
    volatile NativeMultiEditState *state=me_state(window);
    volatile DC *dc=native_gui_BeginPaint((unsigned)window);
    if(ME_I(state,ME_FULL_PAINT)){
        if(ME_U(state,ME_FONT))native_gui_SelectFont((int)(unsigned)dc,(TextLogFont*)ME_U(state,ME_FONT));
        Rect content;native_gui_GetClientRect((unsigned)window,(unsigned*)&content);
        native_gui_SetBrushColor((unsigned)dc,native_gui_GetSysPixelIndex((style&ME_DISABLED)?8:15));
        native_gui_SetBkColor((unsigned)dc,native_gui_GetSysPixelIndex((style&ME_DISABLED)?8:15));
        native_gui_SetTextColor((unsigned)dc,native_gui_GetSysPixelIndex(16));
        content.left=add32(content.left,ME_I(state,ME_LEFT));
        content.top=add32(content.top,ME_I(state,ME_TOP_MARGIN));
        content.right=sub32(content.right,ME_I(state,ME_RIGHT));
        content.bottom=sub32(content.bottom,ME_I(state,ME_BOTTOM_MARGIN));
        native_gui_ClipRectIntersect(dc,&content);
        for(int visual=ME_I(state,ME_TOP);visual<=ME_I(state,ME_BOTTOM);visual=add32(visual,1)){
            unsigned logical=(unsigned)visual;int subline=0;
            if(style&ME_WRAP)native_gui_multiedit_PositionToLine(state,visual,&logical,&subline);
            volatile NativeMultiEditLine *line=native_gui_multiedit_FindLine(state,logical);if(!line)break;
            native_gui_multiedit_MeasureNodeCurrent(window,line);
            if(!ME_I(state,ME_CHAR_COUNT) && ME_I(state,ME_BOTTOM)>=((style&ME_WRAP)?ME_I(state,ME_WRAPPED_LINES):ME_I(state,ME_LINES)))continue;
            unsigned buffer=native_runtime_malloc(1001);if(!buffer)break;
            /* The original password fill is followed by the unconditional
             * line copy. Retain that established drawing order. */
            if(style&ME_PASSWORD_STYLE)native_runtime_memset(buffer,ME_I(state,ME_PASSWORD),(unsigned)ME_I(line,ME_LINE_BYTES));
            native_runtime_memcpy(buffer,(unsigned)ME_TEXT(line),(unsigned)ME_I(line,ME_LINE_BYTES));
            *(volatile u8*)(buffer+(unsigned)ME_I(line,ME_LINE_BYTES))=0;
            int y=add32(me_mul(sub32(visual,ME_I(state,ME_TOP)),ME_I(state,ME_LINE_HEIGHT)),ME_I(state,ME_TOP_MARGIN));
            native_gui_SetBkMode((unsigned)dc,1);
            int x=sub32(ME_I(state,ME_LEFT),ME_I(state,ME_XSCROLL));
            if(style&ME_WRAP){
                int first=ME_I(line,ME_BOUNDARIES+(unsigned)subline*4u);
                int last=ME_I(line,ME_BOUNDARIES+(unsigned)add32(subline,1)*4u);
                int begin=ME_INDEX(state,ME_BYTE_POSITIONS,first),end=ME_INDEX(state,ME_BYTE_POSITIONS,last);
                native_gui_text_TextOutLenAlias((int)(unsigned)dc,x,y,(const signed char*)(buffer+(unsigned)begin),sub32(end,begin));
            }else native_gui_TextOutLen((int)(unsigned)dc,x,y,(const signed char*)buffer,-1);
            native_runtime_free(buffer);
        }
        if(ME_I(state,ME_SEL_LEFT)!=-1){
            draw_selection_snapshot(state);Rect bounds;native_gui_GetClientRect((unsigned)window,(unsigned*)&bounds);
            native_gui_multiedit_ReverseSelection((int)(unsigned)dc,state,bounds);
        }
    }else{
        if(ME_I(state,ME_SEL_LEFT)!=-1){
            Rect bounds;native_gui_GetClientRect((unsigned)window,(unsigned*)&bounds);
            if(ME_I(state,ME_DRAW_LEFT)!=-1)native_gui_multiedit_ReverseSelection((int)(unsigned)dc,state,bounds);
            draw_selection_snapshot(state);native_gui_multiedit_ReverseSelection((int)(unsigned)dc,state,bounds);
        }
        ME_I(state,ME_FULL_PAINT)=1;
    }
    native_gui_EndPaint((unsigned)window,dc);
    if(!(style&ME_READONLY) && native_gui_GetFocus()==(unsigned)window){native_gui_multiedit_UpdateCaret(window);native_gui_ActiveCaret(window);}
}
static void update_visible(volatile NativeMultiEditState *state,unsigned style)
{
    int rows=(style&ME_WRAP)?ME_I(state,ME_WRAPPED_LINES):ME_I(state,ME_LINES);
    if(rows>ME_I(state,ME_PAGE))rows=ME_I(state,ME_PAGE);
    ME_I(state,ME_VISIBLE)=rows;ME_I(state,ME_TOP)=0;
    ME_I(state,ME_BOTTOM)=sub32(rows,1);ME_I(state,ME_ROW)=0;ME_I(state,ME_XSCROLL)=0;
}
static void update_all_wraps(int window,volatile NativeMultiEditState *state)
{
    for(volatile NativeMultiEditLine *line=ME_NODE(state,ME_HEAD);line;line=line->next){
        native_gui_multiedit_BuildWraps(window,state,line);
        ME_I(state,ME_WRAPPED_LINES)=add32(ME_I(state,ME_WRAPPED_LINES),line->wrapped_rows);
    }
}
static void set_dimensions(int window,unsigned style,const Rect *bounds)
{
    volatile NativeMultiEditState *state=me_state(window);
    int available=sub32(sub32(sub32(bounds->bottom,bounds->top),sub32(ME_I(state,ME_TOP_MARGIN),1)),ME_I(state,ME_BOTTOM_MARGIN));
    int page=me_div(available,ME_I(state,ME_LINE_HEIGHT));if(page<0)page=0;
    ME_I(state,ME_PAGE)=page;if(style&ME_WRAP)update_all_wraps(window,state);
    update_visible(state,style);native_gui_multiedit_UpdateScrollbars(window,state,1);
}
static int replace_text(int window,unsigned style,const unsigned char *text)
{
    volatile NativeMultiEditState *state=me_state(window);native_gui_multiedit_FreeLines(state);
    ME_I(state,ME_COLUMN)=0;ME_I(state,ME_ROW)=0;ME_I(state,ME_XSCROLL)=0;
    ME_I(state,ME_LEFT_COLUMN)=0;ME_I(state,ME_TOP)=0;
    ME_I(state,ME_WRAPPED_LINES)=0;ME_I(state,ME_TEXT_LENGTH)=0;
    native_gui_multiedit_SetText(window,state,text,style);
    ME_I(state,ME_ANCHOR_COLUMN)=0;ME_I(state,ME_SAVED_TOP)=0;ME_I(state,ME_SAVED_BOTTOM)=0;
    ME_I(state,ME_ANCHOR_ACTIVE)=0;ME_I(state,ME_UNKNOWN1184)=0;ME_I(state,ME_WRAPPED_LINES)=0;
    update_all_wraps(window,state);update_visible(state,style);
    native_gui_multiedit_MeasureNodeCurrent(window,ME_NODE(state,ME_HEAD));native_gui_HideCaret(window);
    native_gui_InvalidateRect((unsigned)window,0,1);native_gui_multiedit_UpdateScrollbars(window,state,1);
    return ME_U(state,ME_HEAD)?0:-1;
}
static void get_text(int window,unsigned capacity,unsigned destination)
{
    volatile NativeMultiEditState *state=me_state(window);int used=0;
    for(volatile NativeMultiEditLine *line=ME_NODE(state,ME_HEAD);line && used<(int)capacity;line=line->next){
        int count=sub32((int)capacity,used);if(count>ME_I(line,ME_LINE_BYTES))count=ME_I(line,ME_LINE_BYTES);
        native_runtime_memcpy(destination+(unsigned)used,(unsigned)ME_TEXT(line),(unsigned)count);used=add32(used,count);
        if(line->next){*(volatile u8*)(destination+(unsigned)used)=13;used=add32(used,1);*(volatile u8*)(destination+(unsigned)used)=10;used=add32(used,1);}
    }
    *(volatile u8*)(destination+(unsigned)used)=0;
}
static int pointer_down(int window,unsigned style,unsigned wp,unsigned packed,u32 control)
{
    volatile NativeMultiEditState *state=me_state(window);ME_I(state,ME_ANCHOR_ACTIVE)=0;
    unsigned parent=native_gui_GetParent((unsigned)window);
    native_gui_SendNotifyMessage(parent,GUI_NOTIFY_COMMAND,gui_notify_parameter(control,GUI_EDIT_CLICKED),(unsigned)window);
    int scroll=ME_I(state,ME_XSCROLL);
    int row=native_gui_multiedit_LineIndexAtY(state,(int)(packed>>16));if(row<0)return 0;
    row=add32(row,ME_I(state,ME_TOP));
    int total=(style&ME_WRAP)?ME_I(state,ME_WRAPPED_LINES):ME_I(state,ME_LINES);
    if(row>sub32(total,1) || row>ME_I(state,ME_BOTTOM))return 0;
    ME_I(state,ME_ROW)=row;
    int changed=native_gui_multiedit_SetColumnsFromX(window,row,scroll,sub32(add32((unsigned short)packed,scroll),ME_I(state,ME_LEFT)));
    ME_I(state,ME_XSCROLL)=ME_INDEX(state,ME_ADVANCES,ME_I(state,ME_LEFT_COLUMN));
    if(changed){
        if(!(style&ME_READONLY))native_gui_multiedit_UpdateCaret(window);
        native_gui_InvalidateRect((unsigned)window,0,1);
    }else if(!(style&ME_READONLY)){
        native_gui_SetInstantPaint(1);native_gui_multiedit_UpdateCaret(window);native_gui_SetInstantPaint(0);
    }
    native_gui_multiedit_UpdateScrollbars(window,state,1);
    return native_gui_DefaultControlProc(window,CONTROL_MSG_LBUTTONDOWN,wp,packed);
}
/* Private ordinary C handlers are split below and compiled in this TU. */
ME_FN(native_gui_multiedit_Proc)
int native_gui_multiedit_Proc(int window,int message,unsigned wp,unsigned lp)
{
    unsigned style=native_gui_GetWindowStyle((unsigned)window);
    u32 control=native_gui_internal_ControlByKind((unsigned)window);
    volatile NativeMultiEditState *state;
    switch((unsigned)message){
    case CONTROL_MSG_CREATE:if(create_record(window,style)<0)return -1;break;
    case CONTROL_MSG_DESTROY:destroy_record(window);break;
    case DEFAULT_MSG_SIZECHANGED:set_dimensions(window,style,(const Rect*)lp);break;
    case CONTROL_MSG_GETFONT:return (int)ME_U(me_state(window),ME_FONT);
    case CONTROL_MSG_SETFONT:{
        state=me_state(window);unsigned previous=ME_U(state,ME_FONT);ME_U(state,ME_FONT)=lp;
        ME_I(state,ME_LEFT_COLUMN)=0;ME_I(state,ME_COLUMN)=0;
        if(!(style&ME_READONLY))native_gui_multiedit_UpdateCaret(window);
        native_gui_multiedit_UpdateScrollbars(window,state,1);native_gui_InvalidateRect((unsigned)window,0,1);return (int)previous;
    }
    case CONTROL_MSG_KILLFOCUS:
        native_gui_SetInstantPaint(1);state=me_state(window);ME_U(state,ME_FLAGS)&=62u;
        if(!(style&ME_READONLY))native_gui_HideCaret(window);
        me_notify(window,DEFAULT_SIG_EDIT_KILLFOCUS);native_gui_SetInstantPaint(0);break;
    case CONTROL_MSG_SETFOCUS:
        native_gui_SetInstantPaint(0);state=me_state(window);
        if(ME_U(state,ME_FLAGS)&1u){native_gui_SetInstantPaint(0);return 0;}
        ME_U(state,ME_FLAGS)|=1u;native_gui_HideCaret(window);me_notify(window,DEFAULT_SIG_EDIT_SETFOCUS);native_gui_SetInstantPaint(0);
        native_gui_InvalidateRect((unsigned)window,0,1);break;
    case DEFAULT_MSG_ENABLE:
        if(style&ME_DISABLED){if(!wp)return 0;native_gui_ExcludeWindowStyle((unsigned)window,ME_DISABLED);}
        else{if(wp)return 0;native_gui_IncludeWindowStyle((unsigned)window,ME_DISABLED);}
        native_gui_InvalidateRect((unsigned)window,0,1);return 0;
    case DEFAULT_MSG_ERASEBKGND:
        if(!(style&ME_READONLY))native_gui_HideCaret(window);
        native_gui_multiedit_RepaintBackground(window,style,wp,(const Rect*)lp);return 0;
    case DEFAULT_MSG_PAINT:paint_record(window,style);break;
    case DEFAULT_MSG_KEYDOWN:return native_gui_multiedit_OnKeyDown(window,style,wp,lp);
    case DEFAULT_MSG_CHAR:return native_gui_multiedit_OnCharacter(window,style,wp,lp);
    case DEFAULT_MSG_GETDLGCODE:return EDIT_DIALOG_CODE;
    case DEFAULT_MSG_GETTEXTLENGTH:state=me_state(window);return sub32(add32(ME_I(state,ME_TEXT_LENGTH),ME_I(state,ME_LINES)),1);
    case DEFAULT_MSG_GETTEXT:get_text(window,wp,lp);return 0;
    case DEFAULT_MSG_SETTEXT:return replace_text(window,style,(const unsigned char*)lp);
    case CONTROL_MSG_LBUTTONDOWN:return pointer_down(window,style,wp,lp,control);
    case CONTROL_MSG_VSCROLL:return native_gui_multiedit_OnVScroll(window,style,wp,lp);
    case CONTROL_MSG_HSCROLL:return native_gui_multiedit_OnHScroll(window,style,wp,lp);
    case CONTROL_MSG_EDIT_SETREADONLY:
        if(wp)native_gui_IncludeWindowStyle((unsigned)window,ME_READONLY);
        else native_gui_ExcludeWindowStyle((unsigned)window,ME_READONLY);return 0;
    case 0xf0cc:
        state=me_state(window);if(ME_U(state,ME_PASSWORD)==wp || !(style&ME_PASSWORD_STYLE))return 0;
        ME_U(state,ME_PASSWORD)=wp;native_gui_InvalidateRect((unsigned)window,0,1);return 0;
    case 0xf0d2:*(volatile unsigned*)lp=ME_U(me_state(window),ME_PASSWORD);return 0;
    case CONTROL_MSG_EDIT_LIMITTEXT:
        if((int)wp<0)return 0;state=me_state(window);
        if((int)wp<ME_I(state,ME_LINE_LIMIT))ME_U(state,ME_LINE_LIMIT)=wp;
        ME_U(state,ME_LIMIT)=wp;return 0;
    case CONTROL_MSG_EDIT_SETSEL:return native_gui_multiedit_SetSelection(window,style,wp,lp);
    }
    return native_gui_DefaultControlProc(window,message,wp,lp);
}

#include "multiedit_character_impl.h"
#include "multiedit_scroll_messages_impl.h"

/* Temporary state retained by MultiEdit across measurement and reflow.
 * Only wrapped text changes line_rows. Both erase keys also write
 * total_rows in plain and wrapped modes, even without a later read. */
struct NativeMultiEditErase {
    int line_rows;
    int total_rows;
};
_Static_assert(offsetof(struct NativeMultiEditErase,line_rows)==0 &&
               offsetof(struct NativeMultiEditErase,total_rows)==4 &&
               sizeof(struct NativeMultiEditErase)==8,"MultiEdit erase state ABI");
__attribute__((used,aligned(4),section(".bss.native_gui_multiedit_erase")))
volatile struct NativeMultiEditErase native_gui_multiedit_erase;

#include "multiedit_keyboard_impl.h"
