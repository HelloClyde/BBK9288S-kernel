/* SPDX-License-Identifier: Apache-2.0 - private ComboBox/Edit18 recovery. */
#ifndef NATIVE_COMBO_EDIT_H
#define NATIVE_COMBO_EDIT_H
#include "native_subsystems.h"
#include "native_recovered_calls.h"
#include "native_runtime_integer.h"
#include "native_gui_rectangles.h"
#include "native_control_presentation.h"
#define CE_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#include "native_runtime_bytes.h"
/* Neutral names remain for fields whose message ownership is not yet decoded. */
typedef struct native_single_edit_state {
    unsigned flags;
    int text_limit,text_length,caret,caret_in_view,horizontal_start,reserved24,reserved28;
    unsigned mask_character;
    int left_margin,top_margin,right_margin,bottom_margin,user_limit,reserved56,reserved60,reserved64,auxiliary_capacity;
    unsigned char auxiliary[1024],text[3000];
    unsigned font;
} ce_edit_state;
_Static_assert(sizeof(ce_edit_state)==4100 && offsetof(ce_edit_state,auxiliary)==72 && offsetof(ce_edit_state,text)==1096 && offsetof(ce_edit_state,font)==4096,"original Edit allocation and text/font fields");
_Static_assert(offsetof(ce_edit_state,horizontal_start)==20 && offsetof(ce_edit_state,left_margin)==36 && offsetof(ce_edit_state,right_margin)==44,"original edit viewport fields");
typedef struct native_combo_edit_control {
    unsigned type;
    int outer_left,outer_top,outer_right,outer_bottom;
    int client_left,client_top,client_right,client_bottom;
    unsigned style;
    struct NativeControlPresentation presentation;
    unsigned additional_data;
    ce_edit_state *state;
    native_proc4 callback;
    unsigned caption;
    unsigned short identifier,reserved7e;
    native_scrollbar_state vertical,horizontal;
    unsigned main_window,parent;
} ce_control;
_Static_assert(offsetof(ce_control,presentation)==40 &&
               offsetof(ce_control,additional_data)==108 &&
               offsetof(ce_control,caption)==120 && offsetof(ce_control,reserved7e)==126,
               "ce_control window presentation and data offsets");
_Static_assert(offsetof(ce_control,vertical)==128 && offsetof(ce_control,horizontal)==156,
               "Edit and ComboBox scroll bars");
_Static_assert(offsetof(ce_control,main_window)==184 && offsetof(ce_control,parent)==188 &&
               sizeof(ce_control)==192,"control owner and parent prefix");
_Static_assert(offsetof(ce_control,style)==36 && offsetof(ce_control,state)==112 && offsetof(ce_control,callback)==116,"existing canonical control prefix");
_Static_assert(offsetof(ce_control,client_left)==20 && offsetof(ce_control,client_right)==28,"client rectangle fields");
_Static_assert(offsetof(ce_control,additional_data)==108 && offsetof(ce_control,identifier)==124,"control additional data and notification id");
#include "native_gui_system_font_metrics.h"
#include "native_gui_text_byte_boundary.h"
int native_gui_edit_font_width(unsigned);
int native_gui_edit_font_height(unsigned);
int native_gui_edit_client_width(unsigned);
int native_gui_edit_tail_start(unsigned,volatile ce_edit_state*);
int native_gui_edit_visible_bytes(unsigned);
int native_gui_edit_byte_from_x(unsigned,int);
int native_gui_edit_previous_is_second(unsigned char*,int);
int native_gui_edit_is_lead(unsigned char*,int,int);
int native_gui_edit_scroll_start(unsigned,volatile ce_edit_state*,int);
typedef struct native_combo_box_state {
    unsigned short flags,reserved02;
    int field04,field08;
    unsigned edit,list;
    unsigned char *bitmap;
    int button_left,button_top,button_right,button_bottom;
    int list_left,list_top,list_right,list_bottom;
    int field56,item_count;
} ce_combo_state;
_Static_assert(sizeof(ce_combo_state)==64 && offsetof(ce_combo_state,edit)==12 && offsetof(ce_combo_state,list)==16 && offsetof(ce_combo_state,bitmap)==20 && offsetof(ce_combo_state,button_left)==24 && offsetof(ce_combo_state,list_left)==40 && offsetof(ce_combo_state,item_count)==60,"original ComboBox state and child fields");
#include "native_gui_window_calls.h"
#include "native_gui_image_area.h"
#include "native_gui_frames.h"
int native_gui_combobox_draw_button(unsigned,unsigned);
void native_gui_edit_clear_background(unsigned,unsigned,unsigned,const native_gui_rectangle*);
unsigned native_gui_combobox_messages(unsigned,unsigned,unsigned,unsigned);
unsigned native_gui_SetWindowText(unsigned,unsigned);
int native_gui_combobox_register(void);
int native_gui_combobox_unregister(void);
int native_gui_edit_register(void);
void native_gui_edit_unregister(void);
int native_gui_combobox_proc(int,int,unsigned,unsigned);
int native_gui_edit_proc(int,int,unsigned,unsigned);
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_combobox_proc),native_proc4) && __builtin_types_compatible_p(__typeof__(&native_gui_edit_proc),native_proc4),"existing canonical dispatcher callback types");
#include "native_runtime_console.h"
#include "native_gui_messagebox.h"
#include "native_gui_caret.h"
#include "native_gui_caret_dialog.h"
#endif
