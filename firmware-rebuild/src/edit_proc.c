/* SPDX-License-Identifier: Apache-2.0 - original single-line Edit control policy. */
#include "edit_input.h"
void combo_edit_backend_ClipRectIntersect(volatile DC*,const volatile native_gui_rectangle*);

static void ce_paint(unsigned window,unsigned style,volatile ce_control *control)
{
    if(!(style&0x08000000u) || !(((volatile ce_control*)control->parent)->style&0x08000000u))return;
    volatile ce_edit_state *state=control->state;
    volatile DC *dc=native_gui_BeginPaint(window);
    if(state->font)native_gui_SelectFont((int)((unsigned)dc),(struct T_GUI_LogFont*)(state->font));
    Rect client;native_gui_GetClientRect(window,(unsigned*)&client);
    unsigned color=native_gui_GetSysPixelIndex((style&0x04000000u)?8:15);
    native_gui_SetBrushColor((unsigned)dc,color);
    color=native_gui_GetSysPixelIndex((style&0x04000000u)?8:15);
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
            native_gui_SetBkMode((unsigned)dc,1);combo_edit_backend_ClipRectIntersect(dc,&client);
            native_gui_backend_BasicTextOutLen((int)((unsigned)dc),state->left_margin,state->top_margin,(const signed char*)(text),-1);
            native_runtime_free(text);
        }
    }
    native_gui_EndPaint(window,dc);
    if(!(style&0x800u) && native_gui_GetFocus()==window){
        ce_position_caret(window,control,state);combo_edit_backend_ShowCaret((int)window);combo_edit_backend_ActiveCaret((int)window);
    }
}

CE_FN(native_gui_edit_proc)
int native_gui_edit_proc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    volatile ce_control *control=(volatile ce_control*)native_gui_internal_ControlByKind(window);
    unsigned style=control->style;
    switch(message){
    case 0x60:
        if(ce_create(window,style,control)<0)return (unsigned)-1;
        break;
    case 0x64:
        if(!(style&0x800u))combo_edit_backend_DestroyCaret((int)window);
        native_runtime_free((unsigned)control->state);break;
    case 0xb0:native_gui_edit_clear_background(window,style,wp,(const native_gui_rectangle*)lp);break;
    case 0xb1:ce_paint(window,style,control);break;
    case 0xb2:
        if(control->style&0x80000u)control->style&=~0x80000u;
        if(control->style&0x40000u)control->style&=~0x40000u;
        break;
    case 0x30:{
        combo_edit_backend_SetInstantPaint(0);
        volatile ce_edit_state *state=control->state;
        if(state->flags&1u){combo_edit_backend_SetInstantPaint(0);return 0;}
        state->flags|=1u;combo_edit_backend_HideCaret((int)window);ce_notify(window,control,0x100);
        combo_edit_backend_SetInstantPaint(0);ce_invalidate(window);break;
    }
    case 0x31:
        combo_edit_backend_SetInstantPaint(1);control->state->flags&=~1u;
        if(!(style&0x800u))combo_edit_backend_HideCaret((int)window);
        ce_notify(window,control,0x200);combo_edit_backend_SetInstantPaint(0);break;
    case 0x135:
        if(!(style&0x04000000u)){if(wp)return 0;control->style|=0x04000000u;}
        else{if(!wp)return 0;control->style&=~0x04000000u;}
        ce_invalidate(window);return 0;
    case 0x131:{
        unsigned old=control->state->font;control->state->font=lp;
        if(!(style&0x800u))combo_edit_backend_ChangeCaretSize((int)window,1,native_gui_edit_font_height((unsigned)control));
        ce_invalidate(window);return old;
    }
    case 0x130:return control->state->font;
    case 0x122:return 0x19;
    case 0x10:ce_key(window,wp,style,control);return 0;
    case 0x11:ce_character(window,wp,style,control);return 0;
    case 0x132:return (unsigned)control->state->text_length;
    case 0x133:{
        int count=control->state->text_length;
        if(count>(int)wp)count=(int)wp;
        /* A negative advertised capacity cannot designate a C object extent. */
        if(count<0)return 0;
        native_runtime_memcpy(lp,(unsigned)control->state->text,(unsigned)count);
        *(unsigned char*)(lp+(unsigned)count)=0;return (unsigned)count;
    }
    case 0x134:{
        volatile ce_edit_state *state=control->state;
        int length=(int)native_runtime_strlen(lp);
        if(length>state->text_limit)length=state->text_limit;
        if(state->user_limit>=0 && length>state->user_limit)length=state->user_limit;
        state->text_length=length;native_runtime_memcpy((unsigned)state->text,lp,(unsigned)length);
        ce_invalidate(window);native_gui_PostMessage(window,0xf0da,(unsigned)length,0);return 0;
    }
    case 0xf0cf:
        if(wp)control->style|=0x800u;else control->style&=~0x800u;return 0;
    case 0xf0c5:
        if((int)wp>=0)control->state->user_limit=((int)wp<=control->state->text_limit)?(int)wp:-1;
        return 0;
    case 0xf0cc:
        if(control->state->mask_character!=wp && (style&0x20u)){control->state->mask_character=wp;ce_invalidate(window);}
        return 0;
    case 0xf0d2:*(unsigned*)lp=control->state->mask_character;return 0;
    case 0xf0dc:return (unsigned)control->state->caret;
    case 0xf0da:return (unsigned)ce_move_caret(window,wp,style,control);
    case 0x3:ce_notify(window,control,2);break;
    case 0x1:{
        volatile ce_edit_state *state=control->state;
        int next=native_gui_edit_byte_from_x((unsigned)control,(unsigned short)lp);
        if(next!=state->caret_in_view){
            state->caret=ce_add(state->caret,ce_sub(next,state->caret_in_view));state->caret_in_view=next;
            if(!(style&0x800u))ce_position_caret(window,control,state);
        }
        ce_notify(window,control,1);break;
    }
    default:break;
    }
    return (unsigned)native_gui_DefaultControlProc(window,message,wp,lp);
}
