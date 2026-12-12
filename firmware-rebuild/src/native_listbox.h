/* SPDX-License-Identifier: Apache-2.0 - private original ListBox recovery. */
#ifndef NATIVE_LISTBOX_H
#define NATIVE_LISTBOX_H
#include "native_subsystems.h"
#include "native_recovered_calls.h"
#include "native_runtime_integer.h"
#include "native_gui_rectangles.h"
#define LB_FN(n) __attribute__((used,noinline,section(".c_" #n)))

typedef struct native_listbox_item {
    unsigned char *text;
    unsigned flags;
    unsigned icon,additional_data;
    struct native_listbox_item *next;
} lb_item;
/* Remaining names are intentionally neutral until each metrics/draw use is
 * verified; pool/list fields are recovered from original loads/stores. */
typedef struct native_listbox_state {
    unsigned word0;
    int count,top,visible,current,item_height,columns,rows,column_width;
    unsigned font;
    int item_spacing,column_spacing;
    lb_item *items;
    int pool_capacity;
    lb_item *pool,*pool_last,*free_items;
    int horizontal_skip;
    int max_visible_text_length;
    unsigned background_bitmap;
} lb_state;
typedef native_gui_rectangle lb_rect;
typedef struct native_listbox_item_info {
    int insert_position;
    unsigned char *string;
    int check_mark,icon;
} lb_item_info;
_Static_assert(sizeof(lb_item)==20 && offsetof(lb_item,next)==16,"original20B item");
_Static_assert(sizeof(lb_state)==80 && offsetof(lb_state,items)==48 && offsetof(lb_state,pool_capacity)==52 && offsetof(lb_state,pool)==56 && offsetof(lb_state,pool_last)==60 && offsetof(lb_state,free_items)==64,"original80B state");
_Static_assert(offsetof(lb_state,count)==4 && offsetof(lb_state,top)==8 && offsetof(lb_state,visible)==12 && offsetof(lb_state,current)==16 && offsetof(lb_state,item_height)==20 && offsetof(lb_state,columns)==24 && offsetof(lb_state,rows)==28 && offsetof(lb_state,column_width)==32,"viewport state fields");
_Static_assert(offsetof(lb_state,font)==36 && offsetof(lb_state,item_spacing)==40 && offsetof(lb_state,column_spacing)==44 && offsetof(lb_state,horizontal_skip)==68 && offsetof(lb_state,max_visible_text_length)==72 && offsetof(lb_state,background_bitmap)==76,"font/spacing/background fields");
_Static_assert(sizeof(lb_item_info)==16 && offsetof(lb_item_info,string)==4 && offsetof(lb_item_info,check_mark)==8 && offsetof(lb_item_info,icon)==12,"SDK16B ItemInfo");
unsigned native_runtime_malloc(unsigned);
unsigned native_runtime_memset(unsigned,unsigned,unsigned);
void native_runtime_free(unsigned);
void native_gui_caption_free(unsigned);
int native_gui_listbox_pool_init(volatile lb_state*,int);
void native_gui_listbox_content_destroy(volatile lb_state*);
void native_gui_listbox_content_reset(volatile lb_state*);
lb_item *native_gui_listbox_item_allocate(volatile lb_state*);
void native_gui_listbox_item_release(volatile lb_state*,volatile lb_item*);
int native_gui_listbox_item_insert(unsigned,volatile lb_state*,volatile lb_item*,int);
lb_item *native_gui_listbox_item_remove(volatile lb_state*,volatile int*);
lb_item *native_gui_listbox_item_at(volatile lb_state*,int);
int native_gui_listbox_select(unsigned,volatile lb_state*,int);
unsigned native_gui_GetClientRect(unsigned,unsigned*);
int listbox_backend_default_font_height(void);
void native_gui_listbox_metrics(volatile lb_state*,unsigned,lb_rect);
void native_gui_listbox_item_rect(volatile lb_state*,int,int,volatile lb_rect*,unsigned);
void native_gui_listbox_invalidate_item(unsigned,volatile lb_state*,int,unsigned);
int native_gui_listbox_invalidate_from(unsigned,volatile lb_state*,int,unsigned);
typedef struct native_listbox_control_prefix {
    unsigned type_tag;
    unsigned char opaque04[32];
    unsigned style;
    unsigned char opaque28[72];
    lb_state *state;
    native_proc4 callback;
    unsigned caption;
    unsigned short identifier,opaque7e;
} lb_control;
_Static_assert(offsetof(lb_control,style)==36 && offsetof(lb_control,state)==112 && offsetof(lb_control,callback)==116 && offsetof(lb_control,identifier)==124,"original control prefix");
#include "native_gui_scroll_info.h"
typedef T_GUI_ScrollInfo lb_scroll_info;
int native_gui_listbox_find(volatile lb_state*,int,const unsigned char*,unsigned);
int native_gui_listbox_max_visible_text(volatile lb_state*);
void native_gui_listbox_update_scrollbar(unsigned,volatile lb_state*,unsigned);
void native_gui_listbox_change_focus(unsigned,int,int);
unsigned native_gui_internal_ControlByKind(unsigned);
unsigned native_gui_GetParent(unsigned);
unsigned native_gui_GetSysPixelIndex(unsigned);
unsigned native_gui_UnregisterWindowClass(unsigned);
unsigned native_runtime_strlen(unsigned);
unsigned listbox_backend_SetScrollPos(int,int,int);
unsigned listbox_backend_EnableScrollBar(int,int,unsigned);
unsigned listbox_backend_ShowScrollBar(int,int,unsigned);
unsigned listbox_backend_SetScrollInfo(int,int,const lb_scroll_info*,unsigned);
int native_gui_listbox_register(void);
int native_gui_listbox_unregister(void);
int native_gui_listbox_proc(int,int,unsigned,unsigned);
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_listbox_proc),native_proc4),"canonical C dispatcher callback contract");
typedef struct native_listbox_extent {int width,height;} lb_extent;
_Static_assert(sizeof(lb_extent)==8,"SDK text extent");
#include "native_gui_menu_support.h"
static inline void listbox_backend_text_size(const signed char *text,lb_extent *size)
{T_GUI_Extent actual;native_gui_GetSysTabbedTextExtent(text,&actual);size->width=actual.cx;size->height=actual.cy;}
int listbox_backend_character_boundary(unsigned char*,int);
unsigned listbox_backend_check_bitmap(unsigned,int,int,unsigned);
void native_gui_listbox_paint(unsigned,unsigned,volatile lb_state*,lb_rect);
void listbox_backend_ScrollWindow(int,int,int);
#include "native_gui_system_actions.h"
static inline int listbox_backend_WaitPainted(int w){return native_gui_WaitPainted(w);}
int listbox_backend_default_font_width(void);
unsigned native_gui_DestroyControl(unsigned);
#include "native_gui_image_area.h"
static inline void listbox_backend_DrawBitmap(unsigned a0,int a1,int a2,int a3,int a4,unsigned a5)
{native_gui_PutImageArea((int)a0,(int)a1,(int)a2,(int)a3,(int)a4,(unsigned char*)a5);}
#endif
