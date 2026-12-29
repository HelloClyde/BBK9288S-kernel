/* SPDX-License-Identifier: Apache-2.0 - original single-line Edit control policy. */
#include "edit_input.h"
#include "native_edit_control_protocol.h"

static void ce_paint(unsigned window,unsigned style,volatile ce_control *control)
{
    if(!(style&DEFAULT_WS_VISIBLE) || !(((volatile ce_control*)control->parent)->style&DEFAULT_WS_VISIBLE))return;
    volatile ce_edit_state *state=control->state;
    volatile DC *dc=native_gui_BeginPaint(window);
    if(state->font)native_gui_SelectFont((int)((unsigned)dc),(struct T_GUI_LogFont*)(state->font));
    Rect client;native_gui_GetClientRect(window,(unsigned*)&client);
    unsigned color=native_gui_GetSysPixelIndex((style&DEFAULT_WS_DISABLED)?8:15);
    native_gui_SetBrushColor((unsigned)dc,color);
    color=native_gui_GetSysPixelIndex((style&DEFAULT_WS_DISABLED)?8:15);
    native_gui_SetBkColor((unsigned)dc,color);
    native_gui_SetTextColor((unsigned)dc,native_gui_GetSysPixelIndex(16));
    int count=native_gui_edit_visible_bytes((unsigned)control);
    if(count){
        unsigned text=native_runtime_malloc((unsigned)count+1);
        if(text){
            if(style&0x20u)native_runtime_memset(text,42,(unsigned)count);
            else native_runtime_memcpy(text,(unsigned)state->text+(unsigned)state->horizontal_start,(unsigned)count);
            *(unsigned char*)(text+(unsigned)count)=0;
            client.left=ce_add(client.left,state->left_margin);client.top=ce_add(client.top,state->top_margin);
            client.right=ce_sub(client.right,state->right_margin);client.bottom=ce_sub(client.bottom,state->bottom_margin);
            native_gui_SetBkMode((unsigned)dc,1);native_gui_ClipRectIntersect(dc,&client);
            native_gui_TextOutLen((int)((unsigned)dc),state->left_margin,state->top_margin,(const signed char*)(text),-1);
            native_runtime_free(text);
        }
    }
    native_gui_EndPaint(window,dc);
    if(!(style&CONTROL_STY_EDIT_READONLY) && native_gui_GetFocus()==window){
        ce_position_caret(window,control,state);native_gui_ShowCaret((int)window);native_gui_ActiveCaret((int)window);
    }
}

CE_FN(native_gui_edit_proc)
int native_gui_edit_proc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    volatile ce_control *control=(volatile ce_control*)native_gui_internal_ControlByKind(window);
    unsigned style=control->style;
    switch(message){
    case CONTROL_MSG_CREATE:
        if(ce_create(window,style,control)<0)return (unsigned)-1;
        break;
    case CONTROL_MSG_DESTROY:
        if(!(style&CONTROL_STY_EDIT_READONLY))native_gui_DestroyCaret((int)window);
        native_runtime_free((unsigned)control->state);break;
    case DEFAULT_MSG_ERASEBKGND:native_gui_edit_clear_background(window,style,wp,(const native_gui_rectangle*)lp);break;
    case DEFAULT_MSG_PAINT:ce_paint(window,style,control);break;
    case DEFAULT_MSG_NCPAINT:
        if(control->style&DEFAULT_WS_VSCROLL)control->style&=~(unsigned)DEFAULT_WS_VSCROLL;
        if(control->style&DEFAULT_WS_HSCROLL)control->style&=~(unsigned)DEFAULT_WS_HSCROLL;
        break;
    case CONTROL_MSG_SETFOCUS:{
        native_gui_SetInstantPaint(0);
        volatile ce_edit_state *state=control->state;
        if(state->flags&1u){native_gui_SetInstantPaint(0);return 0;}
        state->flags|=1u;native_gui_HideCaret((int)window);ce_notify(window,control,DEFAULT_SIG_EDIT_SETFOCUS);
        native_gui_SetInstantPaint(0);ce_invalidate(window);break;
    }
    case CONTROL_MSG_KILLFOCUS:
        native_gui_SetInstantPaint(1);control->state->flags&=~1u;
        if(!(style&CONTROL_STY_EDIT_READONLY))native_gui_HideCaret((int)window);
        ce_notify(window,control,DEFAULT_SIG_EDIT_KILLFOCUS);native_gui_SetInstantPaint(0);break;
    case DEFAULT_MSG_ENABLE:
        if(!(style&DEFAULT_WS_DISABLED)){if(wp)return 0;control->style|=DEFAULT_WS_DISABLED;}
        else{if(!wp)return 0;control->style&=~(unsigned)DEFAULT_WS_DISABLED;}
        ce_invalidate(window);return 0;
    case CONTROL_MSG_SETFONT:{
        unsigned old=control->state->font;control->state->font=lp;
        if(!(style&CONTROL_STY_EDIT_READONLY))native_gui_ChangeCaretSize((int)window,1,native_gui_edit_font_height((unsigned)control));
        ce_invalidate(window);return old;
    }
    case CONTROL_MSG_GETFONT:return control->state->font;
    case DEFAULT_MSG_GETDLGCODE:return EDIT_DIALOG_CODE;
    case DEFAULT_MSG_KEYDOWN:ce_key(window,wp,style,control);return 0;
    case DEFAULT_MSG_CHAR:ce_character(window,wp,style,control);return 0;
    case DEFAULT_MSG_GETTEXTLENGTH:return (unsigned)control->state->text_length;
    case DEFAULT_MSG_GETTEXT:{
        int count=control->state->text_length;
        if(count>(int)wp)count=(int)wp;
        /* A negative advertised capacity cannot designate a C object extent. */
        if(count<0)return 0;
        native_runtime_memcpy(lp,(unsigned)control->state->text,(unsigned)count);
        *(unsigned char*)(lp+(unsigned)count)=0;return (unsigned)count;
    }
    case DEFAULT_MSG_SETTEXT:{
        volatile ce_edit_state *state=control->state;
        int length=(int)native_runtime_strlen(lp);
        if(length>state->text_limit)length=state->text_limit;
        if(state->user_limit>=0 && length>state->user_limit)length=state->user_limit;
        state->text_length=length;native_runtime_memcpy((unsigned)state->text,lp,(unsigned)length);
        ce_invalidate(window);native_gui_PostMessage(window,CONTROL_MSG_EDIT_MOVECARET,(unsigned)length,0);return 0;
    }
    case CONTROL_MSG_EDIT_SETREADONLY:
        if(wp)control->style|=CONTROL_STY_EDIT_READONLY;else control->style&=~(unsigned)CONTROL_STY_EDIT_READONLY;return 0;
    case CONTROL_MSG_EDIT_LIMITTEXT:
        if((int)wp>=0)control->state->user_limit=((int)wp<=control->state->text_limit)?(int)wp:-1;
        return 0;
    case 0xf0cc:
        if(control->state->mask_character!=wp && (style&0x20u)){control->state->mask_character=wp;ce_invalidate(window);}
        return 0;
    case 0xf0d2:*(unsigned*)lp=control->state->mask_character;return 0;
    case CONTROL_MSG_EDIT_GETCARET:return (unsigned)control->state->caret;
    case CONTROL_MSG_EDIT_MOVECARET:return (unsigned)ce_move_caret(window,wp,style,control);
    case CONTROL_MSG_LBUTTONDBLCLK:ce_notify(window,control,CONTROL_SIG_EDIT_DBLCLK);break;
    case CONTROL_MSG_LBUTTONDOWN:{
        volatile ce_edit_state *state=control->state;
        int next=native_gui_edit_byte_from_x((unsigned)control,(unsigned short)lp);
        if(next!=state->caret_in_view){
            state->caret=ce_add(state->caret,ce_sub(next,state->caret_in_view));state->caret_in_view=next;
            if(!(style&CONTROL_STY_EDIT_READONLY))ce_position_caret(window,control,state);
        }
        ce_notify(window,control,CONTROL_SIG_EDIT_CLICKED);break;
    }
    default:break;
    }
    return (unsigned)native_gui_DefaultControlProc(window,message,wp,lp);
}
