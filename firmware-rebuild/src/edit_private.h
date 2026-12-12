/* SPDX-License-Identifier: Apache-2.0 - shared single-line editor policies. */
#ifndef EDIT_PRIVATE_H
#define EDIT_PRIVATE_H
#include "native_combo_edit.h"
#include "basic_controls_abi.h"
#include "native_gui_focus.h"
static int ce_add(int a,int b){return (int)((unsigned)a+(unsigned)b);}
static int ce_sub(int a,int b){return (int)((unsigned)a-(unsigned)b);}
static int ce_mul(int a,int b){return (int)((unsigned)a*(unsigned)b);}
static int ce_div(int a,int b){return (int)native_runtime_map_divide((unsigned)a,(unsigned)b);}
static void ce_invalidate(unsigned window){native_gui_InvalidateRect(window,0,1);}
static void ce_notify(unsigned window,volatile ce_control *control,unsigned code)
{
    unsigned parent=native_gui_GetParent(window);
    native_gui_SendNotifyMessage(parent,0x120,control->identifier|(code<<16),window);
}
static void ce_position_caret(unsigned window,volatile ce_control *control,volatile ce_edit_state *state)
{
    int width=native_gui_edit_font_width((unsigned)control);
    int x=ce_add(ce_mul(width,state->caret_in_view),state->left_margin);
    combo_edit_backend_SetCaretPos((int)window,x,state->top_margin);
}
typedef struct ce_dc_mapping {
    unsigned char opaque00[64];
    int origin_x,origin_y;
    unsigned char opaque48[40];
    unsigned map_mode;
    int viewport_x,viewport_y,viewport_width,viewport_height;
    int logical_x,logical_y,logical_width,logical_height;
} ce_dc_mapping;
_Static_assert(offsetof(ce_dc_mapping,map_mode)==112 && offsetof(ce_dc_mapping,logical_height)==144,"original DC coordinate mapping fields");
volatile struct native_gui_device_context *native_gui_GetDC(unsigned);
static int ce_create(unsigned window,unsigned style,volatile ce_control *control)
{
    volatile ce_edit_state *state=(volatile ce_edit_state*)native_runtime_malloc(sizeof(ce_edit_state));
    if(!state){combo_edit_backend_printf((const char*)0x2099534);return -1;}
    state->flags=0;state->text_limit=3000;state->caret=0;state->caret_in_view=0;
    state->horizontal_start=0;state->reserved24=0;state->reserved28=0;state->mask_character=42;
    state->left_margin=1;state->top_margin=1;state->right_margin=2;state->bottom_margin=1;
    state->user_limit=-1;state->reserved56=0;state->reserved60=0;state->reserved64=0;
    state->auxiliary_capacity=1024;state->auxiliary[0]=0;
    unsigned caption=control->caption;
    int length=caption?(int)native_runtime_strlen(caption):0;
    /* Keep every normal counted-text byte; oversized input is capped to the
     * fixed object extent instead of storing a length beyond that extent. */
    if(length>3000)length=3000;
    state->text_length=length;
    native_runtime_memcpy((unsigned)state->text,caption,(unsigned)length);state->font=0;
    unsigned returned_dc=(unsigned)native_gui_GetDC(window);
    unsigned effective_dc=returned_dc?returned_dc:0x2292a08;
    int x=state->left_margin,y=1;
    if(style&0x00400000u)x=ce_add(x,combo_edit_backend_Metric(2));
    if(effective_dc!=0x2292a08){
        volatile ce_dc_mapping *dc=(volatile ce_dc_mapping*)effective_dc;
        if(!dc->map_mode){x=ce_add(x,dc->origin_x);y=ce_add(y,dc->origin_y);}
        else{
            x=ce_add(ce_add(ce_div(ce_mul(ce_sub(x,dc->logical_x),dc->viewport_width),dc->logical_width),dc->origin_x),dc->viewport_x);
            y=ce_add(ce_add(ce_div(ce_mul(ce_sub(y,dc->logical_y),dc->viewport_height),dc->logical_height),dc->origin_y),dc->viewport_y);
        }
    }
    (void)y;
    state->left_margin=ce_add(state->left_margin,(int)((0u-((unsigned)x&3u))&3u));
    native_gui_ReleaseDC((volatile struct native_gui_device_context*)returned_dc);
    control->state=(ce_edit_state*)state;
    if(style&0x800u)return 0;
    int height=native_gui_edit_font_height((unsigned)control);
    if(!combo_edit_backend_CreateCaret((int)window,0,1,height)){
        combo_edit_backend_printf((const char*)0x209954c);native_runtime_free((unsigned)state);return -1;
    }
    combo_edit_backend_SetCaretBlinkTime((int)window,200);return 0;
}
static int ce_move_caret(unsigned window,unsigned requested,unsigned style,volatile ce_control *control)
{
    volatile ce_edit_state *state=control->state;
    if(state->caret==(int)requested)return 0;
    int end=(unsigned)state->text_length<requested?state->text_length:(int)requested;
    int first=native_gui_edit_scroll_start((unsigned)control,state,end);
    state->caret=end;
    int boundary=first;
    if(first<state->caret){
        do{if(state->text[boundary]>128)boundary=ce_add(boundary,1);boundary=ce_add(boundary,1);}while(boundary<state->caret);
    }
    if(boundary>state->caret)state->caret=ce_sub(state->caret,1);
    state->caret_in_view=ce_sub(state->caret,first);
    if(state->horizontal_start!=first){combo_edit_backend_HideCaret((int)window);ce_invalidate(window);}
    else if(!(style&0x800u)){
        combo_edit_backend_SetInstantPaint(1);ce_position_caret(window,control,state);combo_edit_backend_SetInstantPaint(0);
    }
    state->horizontal_start=first;return 0;
}
#endif
