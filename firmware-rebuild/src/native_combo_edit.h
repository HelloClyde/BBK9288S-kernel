/* SPDX-License-Identifier: Apache-2.0 - private ComboBox/Edit18 recovery. */
#ifndef NATIVE_COMBO_EDIT_H
#define NATIVE_COMBO_EDIT_H
#include "native_subsystems.h"
#include "native_recovered_calls.h"
#include "native_runtime_integer.h"
#include "native_gui_rectangles.h"
#define CE_FN(n) __attribute__((used,noinline,section(".c_" #n)))
unsigned native_runtime_memset(unsigned,unsigned,unsigned);
unsigned native_runtime_memmove(unsigned,unsigned,unsigned);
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
    unsigned char opaque28[68];
    unsigned additional_data;
    ce_edit_state *state;
    native_proc4 callback;
    unsigned caption;
    unsigned short identifier,reserved7e;
    unsigned char opaque80[56];
    unsigned main_window,parent;
} ce_control;
_Static_assert(offsetof(ce_control,style)==36 && offsetof(ce_control,state)==112 && offsetof(ce_control,callback)==116,"existing canonical control prefix");
_Static_assert(offsetof(ce_control,client_left)==20 && offsetof(ce_control,client_right)==28,"client rectangle fields");
_Static_assert(offsetof(ce_control,additional_data)==108 && offsetof(ce_control,identifier)==124,"control additional data and notification id");
int combo_edit_backend_FontWidth(void);
int combo_edit_backend_FontHeight(void);
int combo_edit_backend_CharacterBoundary(unsigned char*,int);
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
unsigned combo_edit_backend_GetAdditionalData2(int);
#include "native_gui_image_area.h"
static inline void combo_edit_backend_PutImageArea(unsigned a0,int a1,int a2,int a3,int a4,const unsigned char* a5)
{native_gui_PutImageArea((int)a0,a1,a2,a3,a4,(unsigned char*)a5);}
void combo_edit_backend_DrawHVDotLine(unsigned,int,int,int,unsigned);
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
struct native_console_stream;
extern struct native_console_stream *volatile combo_edit_stderr;
int combo_edit_backend_fprintf(struct native_console_stream*,const char*,...);
int combo_edit_backend_printf(const char*,...);
int combo_edit_backend_Metric(int);
extern volatile int combo_edit_desktop_bottom;
extern volatile unsigned combo_edit_saved_background;
#include "native_gui_bitmap.h"
unsigned combo_edit_backend_CreateCaret(int,T_GUI_Bitmap*,int,int);
unsigned combo_edit_backend_ChangeCaretSize(int,int,int);
unsigned combo_edit_backend_ActiveCaret(int);
unsigned combo_edit_backend_DestroyCaret(int);
unsigned combo_edit_backend_HideCaret(int);
unsigned combo_edit_backend_ShowCaret(int);
unsigned combo_edit_backend_SetCaretPos(int,int,int);
unsigned combo_edit_backend_SetCaretBlinkTime(int,unsigned);
void combo_edit_backend_SetInstantPaint(unsigned);
#endif
