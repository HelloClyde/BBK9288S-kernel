/* SPDX-License-Identifier: Apache-2.0 - shared single-line editor policies. */
#ifndef EDIT_PRIVATE_H
#define EDIT_PRIVATE_H
#include "native_rom_tail_views.h"
#include "native_gui_dc_fields.h"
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
    native_gui_SetCaretPos((int)window,x,state->top_margin);
}
volatile struct native_gui_device_context *native_gui_GetDC(unsigned);
static int ce_create(unsigned window,unsigned style,volatile ce_control *control)
{
    volatile ce_edit_state *state=(volatile ce_edit_state*)native_runtime_malloc(sizeof(ce_edit_state));
    if(!state){native_runtime_printf((const char*)BBK_ROM_EDIT(allocation_error));return -1;}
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
    unsigned effective_dc=returned_dc?returned_dc:BBK_DC_SCREEN_ADDR;
    int x=state->left_margin,y=1;
    if(style&0x00400000u)x=ce_add(x,native_gui_messagebox_GetMainWinMetrics(BBK_MWM_BORDER));
    if(effective_dc!=BBK_DC_SCREEN_ADDR){
        volatile struct NativeGuiDcFields *dc=&((volatile struct NativeGuiDcPrefix*)effective_dc)->fields;
        if(!dc->map_mode){x=ce_add(x,dc->bounds.left);y=ce_add(y,dc->bounds.top);}
        else{
            x=ce_add(ce_add(ce_div(ce_mul(ce_sub(x,dc->logical_x),dc->viewport_width),dc->logical_width),dc->bounds.left),dc->viewport_x);
            y=ce_add(ce_add(ce_div(ce_mul(ce_sub(y,dc->logical_y),dc->viewport_height),dc->logical_height),dc->bounds.top),dc->viewport_y);
        }
    }
    (void)y;
    state->left_margin=ce_add(state->left_margin,(int)((0u-((unsigned)x&3u))&3u));
    native_gui_ReleaseDC((volatile struct native_gui_device_context*)returned_dc);
    control->state=(ce_edit_state*)state;
    if(style&0x800u)return 0;
    int height=native_gui_edit_font_height((unsigned)control);
    if(!native_gui_CreateCaret((int)window,0,1,height)){
        native_runtime_printf((const char*)BBK_ROM_EDIT(caret_error));native_runtime_free((unsigned)state);return -1;
    }
    native_gui_SetCaretBlinkTime((int)window,200);return 0;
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
    if(state->horizontal_start!=first){native_gui_HideCaret((int)window);ce_invalidate(window);}
    else if(!(style&0x800u)){
        native_gui_SetInstantPaint(1);ce_position_caret(window,control,state);native_gui_SetInstantPaint(0);
    }
    state->horizontal_start=first;return 0;
}
#endif
