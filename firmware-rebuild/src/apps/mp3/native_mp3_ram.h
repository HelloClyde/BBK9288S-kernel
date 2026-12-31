/* SPDX-License-Identifier: Apache-2.0
 * Companion declarations for native_mp3.h. RAM access remains at fixed
 * physical addresses so C33 object bytes and relocation operands stay exact.
 * Only observed bytes are allocated, with no implicit startup initialization.
 */
#ifndef BBK_MP3_RAM_H
#define BBK_MP3_RAM_H
#include "native_media_addresses.h"

typedef struct {unsigned key_down,previous,selected,tapped;} mp3_selection_state;
typedef struct {
    unsigned char kind,index;
    unsigned short initial;
    unsigned top,bottom;
} mp3_setup_state;
typedef struct {unsigned bottom,top,x,y;mp3_node tail;} mp3_edit_state;
typedef struct {
    unsigned char marquee_width,overlay_reset;
    unsigned short columns,rows;
} mp3_display_state;
typedef struct {unsigned count,index,kind,layout;} mp3_skin_state;

_Static_assert(offsetof(mp3_controls,window)==8,"media control owner");
_Static_assert(BBK_MP3_CONTROLS_WINDOW_ADDR==0x22f8660u,"media control owner address");
extern mp3_controls volatile native_mp3_ram_controls;
_Static_assert(sizeof(native_mp3_ram_controls)==28,"native_mp3_ram_controls");
extern native_gui_power_media_context_prefix volatile native_mp3_ram_context;
_Static_assert(sizeof(native_mp3_ram_context)==1100,"native_mp3_ram_context");
#define BBK_MP3_RESET_BEFORE_POINT_BASE 0x2307fb4u
extern unsigned char volatile native_mp3_ram_reset_before_point;
_Static_assert(sizeof(native_mp3_ram_reset_before_point)==1,"native_mp3_ram_reset_before_point");
#define BBK_MP3_DOWN_BASE 0x2307fb8u
extern mp3_point volatile native_mp3_ram_down;
_Static_assert(sizeof(native_mp3_ram_down)==8,"native_mp3_ram_down");
#define BBK_MP3_RESET_AFTER_POINT_BASE 0x2307fc0u
extern unsigned char volatile native_mp3_ram_reset_after_point;
_Static_assert(sizeof(native_mp3_ram_reset_after_point)==1,"native_mp3_ram_reset_after_point");
#define BBK_MP3_PRESSED_BASE 0x2307fc4u
extern unsigned volatile native_mp3_ram_pressed;
_Static_assert(sizeof(native_mp3_ram_pressed)==4,"native_mp3_ram_pressed");
#define BBK_MP3_DRAG_BASE 0x2307fc8u
extern unsigned char volatile native_mp3_ram_drag;
_Static_assert(sizeof(native_mp3_ram_drag)==1,"native_mp3_ram_drag");
#define BBK_MP3_SELECTION_BASE 0x2307fccu
extern mp3_selection_state volatile native_mp3_ram_selection;
_Static_assert(sizeof(native_mp3_ram_selection)==16,"native_mp3_ram_selection");
#define BBK_MP3_SELECTION_KEY_DOWN_ADDR (BBK_MP3_SELECTION_BASE+(unsigned)offsetof(mp3_selection_state,key_down))
_Static_assert(BBK_MP3_SELECTION_KEY_DOWN_ADDR==0x2307fccu,"mp3_selection_state.key_down");
#define BBK_MP3_SELECTION_PREVIOUS_ADDR (BBK_MP3_SELECTION_BASE+(unsigned)offsetof(mp3_selection_state,previous))
_Static_assert(BBK_MP3_SELECTION_PREVIOUS_ADDR==0x2307fd0u,"mp3_selection_state.previous");
#define BBK_MP3_SELECTION_SELECTED_ADDR (BBK_MP3_SELECTION_BASE+(unsigned)offsetof(mp3_selection_state,selected))
_Static_assert(BBK_MP3_SELECTION_SELECTED_ADDR==0x2307fd4u,"mp3_selection_state.selected");
#define BBK_MP3_SELECTION_TAPPED_ADDR (BBK_MP3_SELECTION_BASE+(unsigned)offsetof(mp3_selection_state,tapped))
_Static_assert(BBK_MP3_SELECTION_TAPPED_ADDR==0x2307fd8u,"mp3_selection_state.tapped");
#define BBK_MP3_SETUP_BASE 0x2307fe0u
extern mp3_setup_state volatile native_mp3_ram_setup;
_Static_assert(sizeof(native_mp3_ram_setup)==12,"native_mp3_ram_setup");
#define BBK_MP3_SETUP_KIND_ADDR (BBK_MP3_SETUP_BASE+(unsigned)offsetof(mp3_setup_state,kind))
_Static_assert(BBK_MP3_SETUP_KIND_ADDR==0x2307fe0u,"mp3_setup_state.kind");
#define BBK_MP3_SETUP_INDEX_ADDR (BBK_MP3_SETUP_BASE+(unsigned)offsetof(mp3_setup_state,index))
_Static_assert(BBK_MP3_SETUP_INDEX_ADDR==0x2307fe1u,"mp3_setup_state.index");
#define BBK_MP3_SETUP_INITIAL_ADDR (BBK_MP3_SETUP_BASE+(unsigned)offsetof(mp3_setup_state,initial))
_Static_assert(BBK_MP3_SETUP_INITIAL_ADDR==0x2307fe2u,"mp3_setup_state.initial");
#define BBK_MP3_SETUP_TOP_ADDR (BBK_MP3_SETUP_BASE+(unsigned)offsetof(mp3_setup_state,top))
_Static_assert(BBK_MP3_SETUP_TOP_ADDR==0x2307fe4u,"mp3_setup_state.top");
#define BBK_MP3_SETUP_BOTTOM_ADDR (BBK_MP3_SETUP_BASE+(unsigned)offsetof(mp3_setup_state,bottom))
_Static_assert(BBK_MP3_SETUP_BOTTOM_ADDR==0x2307fe8u,"mp3_setup_state.bottom");
#define BBK_MP3_SETUP_PAINTED_BASE 0x2307fecu
extern unsigned char volatile native_mp3_ram_setup_painted;
_Static_assert(sizeof(native_mp3_ram_setup_painted)==1,"native_mp3_ram_setup_painted");
#define BBK_MP3_SETUP_DOWN_BASE 0x2307ff0u
extern mp3_point volatile native_mp3_ram_setup_down;
_Static_assert(sizeof(native_mp3_ram_setup_down)==8,"native_mp3_ram_setup_down");
#define BBK_MP3_SETUP_DOWN_X_ADDR (BBK_MP3_SETUP_DOWN_BASE+(unsigned)offsetof(mp3_point,x))
_Static_assert(BBK_MP3_SETUP_DOWN_X_ADDR==0x2307ff0u,"mp3_point.x");
#define BBK_MP3_SETUP_DOWN_Y_ADDR (BBK_MP3_SETUP_DOWN_BASE+(unsigned)offsetof(mp3_point,y))
_Static_assert(BBK_MP3_SETUP_DOWN_Y_ADDR==0x2307ff4u,"mp3_point.y");
#define BBK_MP3_EDIT_TITLE_BASE 0x2307ff8u
extern char volatile native_mp3_ram_edit_title[1024];
_Static_assert(sizeof(native_mp3_ram_edit_title)==1024,"native_mp3_ram_edit_title");
#define BBK_MP3_EDIT_LIST_BASE 0x23083f8u
extern unsigned volatile native_mp3_ram_edit_list;
_Static_assert(sizeof(native_mp3_ram_edit_list)==4,"native_mp3_ram_edit_list");
#define BBK_MP3_EDIT_KIND_BASE 0x23083fcu
extern unsigned char volatile native_mp3_ram_edit_kind;
_Static_assert(sizeof(native_mp3_ram_edit_kind)==1,"native_mp3_ram_edit_kind");
#define BBK_MP3_EDIT_BASE 0x2308400u
extern mp3_edit_state volatile native_mp3_ram_edit;
_Static_assert(sizeof(native_mp3_ram_edit)==20,"native_mp3_ram_edit");
#define BBK_MP3_EDIT_BOTTOM_ADDR (BBK_MP3_EDIT_BASE+(unsigned)offsetof(mp3_edit_state,bottom))
_Static_assert(BBK_MP3_EDIT_BOTTOM_ADDR==0x2308400u,"mp3_edit_state.bottom");
#define BBK_MP3_EDIT_TOP_ADDR (BBK_MP3_EDIT_BASE+(unsigned)offsetof(mp3_edit_state,top))
_Static_assert(BBK_MP3_EDIT_TOP_ADDR==0x2308404u,"mp3_edit_state.top");
#define BBK_MP3_EDIT_X_ADDR (BBK_MP3_EDIT_BASE+(unsigned)offsetof(mp3_edit_state,x))
_Static_assert(BBK_MP3_EDIT_X_ADDR==0x2308408u,"mp3_edit_state.x");
#define BBK_MP3_EDIT_Y_ADDR (BBK_MP3_EDIT_BASE+(unsigned)offsetof(mp3_edit_state,y))
_Static_assert(BBK_MP3_EDIT_Y_ADDR==0x230840cu,"mp3_edit_state.y");
#define BBK_MP3_EDIT_TAIL_ADDR (BBK_MP3_EDIT_BASE+(unsigned)offsetof(mp3_edit_state,tail))
_Static_assert(BBK_MP3_EDIT_TAIL_ADDR==0x2308410u,"mp3_edit_state.tail");
#define BBK_MP3_DISPLAY_BASE 0x2308414u
extern mp3_display_state volatile native_mp3_ram_display;
_Static_assert(sizeof(native_mp3_ram_display)==6,"native_mp3_ram_display");
#define BBK_MP3_DISPLAY_MARQUEE_WIDTH_ADDR (BBK_MP3_DISPLAY_BASE+(unsigned)offsetof(mp3_display_state,marquee_width))
_Static_assert(BBK_MP3_DISPLAY_MARQUEE_WIDTH_ADDR==0x2308414u,"mp3_display_state.marquee_width");
#define BBK_MP3_DISPLAY_OVERLAY_RESET_ADDR (BBK_MP3_DISPLAY_BASE+(unsigned)offsetof(mp3_display_state,overlay_reset))
_Static_assert(BBK_MP3_DISPLAY_OVERLAY_RESET_ADDR==0x2308415u,"mp3_display_state.overlay_reset");
#define BBK_MP3_DISPLAY_COLUMNS_ADDR (BBK_MP3_DISPLAY_BASE+(unsigned)offsetof(mp3_display_state,columns))
_Static_assert(BBK_MP3_DISPLAY_COLUMNS_ADDR==0x2308416u,"mp3_display_state.columns");
#define BBK_MP3_DISPLAY_ROWS_ADDR (BBK_MP3_DISPLAY_BASE+(unsigned)offsetof(mp3_display_state,rows))
_Static_assert(BBK_MP3_DISPLAY_ROWS_ADDR==0x2308418u,"mp3_display_state.rows");
#define BBK_MP3_CONFIG_CHANGED_BASE 0x230841au
extern unsigned char volatile native_mp3_ram_config_changed;
_Static_assert(sizeof(native_mp3_ram_config_changed)==1,"native_mp3_ram_config_changed");
#define BBK_MP3_EDIT_PATH_BASE 0x230841cu
extern char volatile native_mp3_ram_edit_path[1024];
_Static_assert(sizeof(native_mp3_ram_edit_path)==1024,"native_mp3_ram_edit_path");
#define BBK_MP3_SKIN_BASE 0x230881cu
extern mp3_skin_state volatile native_mp3_ram_skin;
_Static_assert(sizeof(native_mp3_ram_skin)==16,"native_mp3_ram_skin");
#define BBK_MP3_SKIN_COUNT_ADDR (BBK_MP3_SKIN_BASE+(unsigned)offsetof(mp3_skin_state,count))
_Static_assert(BBK_MP3_SKIN_COUNT_ADDR==0x230881cu,"mp3_skin_state.count");
#define BBK_MP3_SKIN_INDEX_ADDR (BBK_MP3_SKIN_BASE+(unsigned)offsetof(mp3_skin_state,index))
_Static_assert(BBK_MP3_SKIN_INDEX_ADDR==0x2308820u,"mp3_skin_state.index");
#define BBK_MP3_SKIN_KIND_ADDR (BBK_MP3_SKIN_BASE+(unsigned)offsetof(mp3_skin_state,kind))
_Static_assert(BBK_MP3_SKIN_KIND_ADDR==0x2308824u,"mp3_skin_state.kind");
#define BBK_MP3_SKIN_LAYOUT_ADDR (BBK_MP3_SKIN_BASE+(unsigned)offsetof(mp3_skin_state,layout))
_Static_assert(BBK_MP3_SKIN_LAYOUT_ADDR==0x2308828u,"mp3_skin_state.layout");
#define BBK_MP3_FONT_BASE 0x230882cu
extern TextLogFont * volatile native_mp3_ram_font;
_Static_assert(sizeof(native_mp3_ram_font)==4,"native_mp3_ram_font");
#define BBK_MP3_RESET_AFTER_FONT_BASE 0x2308830u
extern unsigned char volatile native_mp3_ram_reset_after_font;
_Static_assert(sizeof(native_mp3_ram_reset_after_font)==1,"native_mp3_ram_reset_after_font");
#define BBK_MP3_UI_BASE 0x2308834u
extern mp3_controls_ref volatile native_mp3_ram_ui;
_Static_assert(sizeof(native_mp3_ram_ui)==4,"native_mp3_ram_ui");
#define BBK_MP3_MEDIA_BASE 0x2308838u
extern mp3_context volatile native_mp3_ram_media;
_Static_assert(sizeof(native_mp3_ram_media)==4,"native_mp3_ram_media");
#define BBK_MP3_SECONDARY_BASE 0x230883cu
extern unsigned volatile native_mp3_ram_secondary;
_Static_assert(sizeof(native_mp3_ram_secondary)==4,"native_mp3_ram_secondary");
#endif
