/* SPDX-License-Identifier: Apache-2.0 - original single-line text viewport policy. */
#include "native_combo_edit.h"
static int add(int a,int b){return (int)((unsigned)a+(unsigned)b);}
static int subtract(int a,int b){return (int)((unsigned)a-(unsigned)b);}
static int multiply(int a,int b){return (int)((unsigned)a*(unsigned)b);}
static volatile ce_edit_state *state_of(unsigned window){return ((volatile ce_control*)window)->state;}
CE_FN(native_gui_edit_font_width)
int native_gui_edit_font_width(unsigned window)
{
    unsigned font=state_of(window)->font;
    if(!font)return combo_edit_backend_FontWidth();
    return *(volatile int*)(font+56)/2;
}
CE_FN(native_gui_edit_font_height)
int native_gui_edit_font_height(unsigned window)
{
    unsigned font=state_of(window)->font;
    return font?*(volatile int*)(font+56):combo_edit_backend_FontHeight();
}
CE_FN(native_gui_edit_client_width)
int native_gui_edit_client_width(unsigned window)
{
    volatile ce_control *control=(volatile ce_control*)window;
    int width=subtract(control->client_right,control->client_left);
    volatile ce_edit_state *state=state_of(window);
    return subtract(subtract(width,state->left_margin),state->right_margin);
}
CE_FN(native_gui_edit_tail_start)
int native_gui_edit_tail_start(unsigned window,volatile ce_edit_state *state)
{
    int available=native_gui_edit_client_width(window),length=state->text_length;
    int start=state->horizontal_start;
    for(;;){
        int width=native_gui_edit_font_width(window);
        if(multiply(subtract(length,start),width)<available)return start;
        if(state->text[start]>128){start=add(start,1);if(start<state->text_length)start=add(start,1);}
        else start=add(start,1);
    }
}
CE_FN(native_gui_edit_visible_bytes)
int native_gui_edit_visible_bytes(unsigned window)
{
    int available=native_gui_edit_client_width(window),bytes=0,width=0;
    volatile ce_edit_state *state=state_of(window);
    int position=state->horizontal_start;
    while(position<state->text_length){
        int step=1;
        if(state->text[position]>128){
            position=add(position,1);
            if(position>=state->text_length){position=add(position,1);continue;}
            step=2;
        }
        bytes=add(bytes,step);
        int character_width=native_gui_edit_font_width(window);
        width=add(width,multiply(character_width,step));
        if(width>available)return bytes>0?subtract(bytes,step):bytes;
        position=add(position,1);
    }
    return bytes;
}
CE_FN(native_gui_edit_byte_from_x)
int native_gui_edit_byte_from_x(unsigned window,int x)
{
    volatile ce_edit_state *state=state_of(window);
    int relative_x=subtract(x,state->left_margin),width=0,bytes=0,position=state->horizontal_start;
    for(;;){
        if(position>=state->text_length)break;
        int character_width=native_gui_edit_font_width(window);
        if(add(width,character_width>>1)>=relative_x)break;
        int step=1;
        if(state->text[position]>128){position=add(position,1);if(position<state->text_length)step=2;}
        width=add(width,multiply(native_gui_edit_font_width(window),step));
        bytes=add(bytes,step);position=add(position,1);
    }
    if(!bytes && state->caret){
        if((signed char)state->text[state->horizontal_start]<0)return 2;
        return state->horizontal_start!=0;
    }
    return bytes;
}
CE_FN(native_gui_edit_previous_is_second)
int native_gui_edit_previous_is_second(unsigned char *text,int index)
{
    if(index<=1)return 0;
    return combo_edit_backend_CharacterBoundary(text,subtract(index,1))==1;
}
CE_FN(native_gui_edit_is_lead)
int native_gui_edit_is_lead(unsigned char *text,int length,int index)
{
    if(index>subtract(length,2))return 0;
    return (signed char)text[index]<0;
}
CE_FN(native_gui_edit_scroll_start)
int native_gui_edit_scroll_start(unsigned window,volatile ce_edit_state *state,int end)
{
    int available=native_gui_edit_client_width(window),position=0;
    for(;;){
        int width=native_gui_edit_font_width(window);
        if((unsigned)multiply(subtract(end,position),width)<(unsigned)available)return position;
        /* MOVECARET accepts a byte offset. A request inside a double-byte
         * character can make the factory scan jump past end and underflow
         * its unsigned remaining-width product. Return the previous boundary
         * so the caller's existing boundary adjustment can finish safely.
         * Finite ordinary paths preserve their calls and results exactly. */
        if(position>=end || position>=state->text_length || position>=3000)return position;
        int next=add(position,1);
        if(state->text[position]>128){
            if(next<state->text_length && next<3000 && state->text[next]>128)next=add(next,1);
        }
        if(next>end)return position;
        position=next;
    }
}
