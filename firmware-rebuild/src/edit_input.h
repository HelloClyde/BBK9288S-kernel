/* SPDX-License-Identifier: Apache-2.0 - single-line editor byte/caret input policies. */
#ifndef EDIT_INPUT_H
#define EDIT_INPUT_H
#include "edit_private.h"
static void ce_caret_redraw(unsigned window)
{combo_edit_backend_HideCaret((int)window);ce_invalidate(window);}
static void ce_backspace(unsigned window,unsigned style,volatile ce_control *control)
{
    volatile ce_edit_state *state=control->state;
    if((style&0x800u)||!state->caret)return;
    int step=native_gui_edit_previous_is_second((unsigned char*)state->text,state->caret)?2:1;
    int position=state->caret;
    while(position<state->text_length){state->text[ce_sub(position,step)]=state->text[position];position=ce_add(position,1);}
    state->text_length=ce_sub(state->text_length,step);state->caret=ce_sub(state->caret,step);
    state->caret_in_view=ce_sub(state->caret_in_view,step);
    int x;
    if(!state->caret_in_view && state->caret){
        int previous=native_gui_edit_previous_is_second((unsigned char*)state->text,state->caret)?2:1;
        state->horizontal_start=ce_sub(state->horizontal_start,previous);state->caret_in_view=previous;
        x=state->left_margin;
    }else x=ce_add(ce_mul(native_gui_edit_font_width((unsigned)control),state->caret_in_view),state->left_margin);
    Rect rectangle={x,state->top_margin,ce_sub(control->client_right,control->client_left),ce_sub(control->client_bottom,control->client_top)};
    combo_edit_backend_HideCaret((int)window);native_gui_InvalidateRect(window,&rectangle,1);
    ce_notify(window,control,0x300);
}
static void ce_key(unsigned window,unsigned key,unsigned style,volatile ce_control *control)
{
    volatile ce_edit_state *state=control->state;
    switch(key){
    case 0x1c:ce_notify(window,control,0x700);return;
    case 0x0e:case 0x6f:ce_backspace(window,style,control);return;
    case 0x6e:state->flags^=8u;return;
    case 0x66:
        if(!state->caret)return;
        state->caret=0;state->caret_in_view=0;
        if(state->horizontal_start)ce_caret_redraw(window);
        else if(!(style&0x800u))ce_position_caret(window,control,state);
        state->horizontal_start=0;return;
    case 0x6b:{
        if(state->caret==state->text_length)return;
        int first=native_gui_edit_tail_start((unsigned)control,state);
        state->caret=state->text_length;state->caret_in_view=ce_sub(state->caret,first);
        if(state->horizontal_start!=first)ce_caret_redraw(window);
        else if(!(style&0x800u))ce_position_caret(window,control,state);
        state->horizontal_start=first;return;
    }
    case 0x69:{
        if(!state->caret)return;
        int step=native_gui_edit_previous_is_second((unsigned char*)state->text,state->caret)?2:1;
        state->caret=ce_sub(state->caret,step);state->caret_in_view=ce_sub(state->caret_in_view,step);
        unsigned redraw=0;
        if(!state->caret_in_view && state->caret){
            int previous=native_gui_edit_previous_is_second((unsigned char*)state->text,state->caret)?2:1;
            state->horizontal_start=ce_sub(state->horizontal_start,previous);state->caret_in_view=previous;redraw=1;
        }else if(state->caret_in_view<0){state->horizontal_start=0;state->caret_in_view=0;}
        if(redraw)ce_caret_redraw(window);
        else if(!(style&0x800u)){
            combo_edit_backend_SetInstantPaint(1);ce_position_caret(window,control,state);combo_edit_backend_SetInstantPaint(0);
        }
        return;
    }
    case 0x6a:{
        if(state->caret==state->text_length)return;
        int advance,scroll;
        if(native_gui_edit_is_lead((unsigned char*)state->text,state->text_length,state->horizontal_start)){
            scroll=2;advance=native_gui_edit_is_lead((unsigned char*)state->text,state->text_length,state->caret)?2:1;
        }else if(native_gui_edit_is_lead((unsigned char*)state->text,state->text_length,state->caret)){
            scroll=native_gui_edit_is_lead((unsigned char*)state->text,state->text_length,ce_add(state->horizontal_start,1))?3:2;advance=2;
        }else{scroll=1;advance=1;}
        state->caret=ce_add(state->caret,advance);state->caret_in_view=ce_add(state->caret_in_view,advance);
        int pixels=ce_mul(native_gui_edit_font_width((unsigned)control),state->caret_in_view);
        if(pixels>native_gui_edit_client_width((unsigned)control)){
            state->horizontal_start=ce_add(state->horizontal_start,scroll);
            state->caret_in_view=ce_sub(state->caret,state->horizontal_start);ce_caret_redraw(window);
        }else if(!(style&0x800u)){
            combo_edit_backend_SetInstantPaint(1);ce_position_caret(window,control,state);combo_edit_backend_SetInstantPaint(0);
        }
        return;
    }
    default:return;
    }
}
static void ce_character(unsigned window,unsigned word,unsigned style,volatile ce_control *control)
{
    if(style&0x800u)return;
    volatile ce_edit_state *state=control->state;
    unsigned char incoming[2];unsigned short code=(unsigned short)word;
    int count;
    incoming[0]=(unsigned char)code;
    if(code>>8){incoming[1]=(unsigned char)(code>>8);count=2;}
    else{count=1;int c=(signed char)incoming[0];if(c==0 || c==27 || (c>=7 && c<=13))return;}
    int growth=count;
    if((state->flags&8u) && state->caret!=state->text_length){
        if(native_gui_edit_is_lead((unsigned char*)state->text,state->text_length,state->caret))growth=count==2?0:-1;
        else growth=count==2?1:0;
    }
    if(ce_add(state->text_length,growth)>state->text_limit ||
       (state->user_limit>=0 && ce_add(state->text_length,growth)>state->user_limit)){
        ce_notify(window,control,0x501);return;
    }
    if(growth==-1){
        int position=state->caret;
        while(position<ce_sub(state->text_length,1)){
            state->text[position]=state->text[ce_add(position,1)];position=ce_add(position,1);
        }
    }else if(growth>0){
        /* The factory moves the preceding representation byte as well. It
         * belongs to this allocated state (the last auxiliary byte at caret0).
         * Use integer addresses through the existing custom memory provider,
         * avoiding a C pointer before the text subarray. */
        unsigned position=(unsigned)state->text+(unsigned)state->caret;
        native_runtime_memmove(position+(unsigned)growth-1u,position-1u,
            (unsigned)ce_add(ce_sub(state->text_length,state->caret),1));
    }
    for(int index=0;index<count;++index)state->text[ce_add(state->caret,index)]=incoming[index];
    state->caret=ce_add(state->caret,count);state->caret_in_view=ce_add(state->caret_in_view,count);
    state->text_length=ce_add(state->text_length,growth);
    int pixels=ce_mul(native_gui_edit_font_width((unsigned)control),state->caret_in_view);
    if(pixels>native_gui_edit_client_width((unsigned)control)){
        int scroll=2;
        if(!native_gui_edit_is_lead((unsigned char*)state->text,state->text_length,state->horizontal_start)){
            scroll=1;
            if(count==2)scroll=native_gui_edit_is_lead((unsigned char*)state->text,state->text_length,ce_add(state->horizontal_start,1))?3:2;
        }
        state->horizontal_start=ce_add(state->horizontal_start,scroll);
        state->caret_in_view=ce_sub(state->caret,state->horizontal_start);
    }
    Rect rectangle={state->left_margin,state->top_margin,ce_sub(control->client_right,control->client_left),ce_sub(control->client_bottom,control->client_top)};
    combo_edit_backend_HideCaret((int)window);native_gui_InvalidateRect(window,&rectangle,1);
    ce_notify(window,control,0x300);
}
#endif
