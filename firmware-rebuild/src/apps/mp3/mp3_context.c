/* SPDX-License-Identifier: Apache-2.0
 * Built-in player context shared with the power and media callback paths. */
#include "native_mp3.h"
RM_FN(native_mp3_MediaContext)
mp3_context native_mp3_MediaContext(void){return (mp3_context)BBK_MP3_CONTEXT_BASE;}
RM_FN(native_mp3_Controls)
mp3_controls_ref native_mp3_Controls(void){return (mp3_controls_ref)BBK_MP3_CONTROLS_BASE;}

/* These NOBITS objects are not part of the startup copy. */
__attribute__((used,aligned(4),section(".bss.native_mp3_ram_controls")))
mp3_controls volatile native_mp3_ram_controls;
__attribute__((used,aligned(4),section(".bss.native_mp3_ram_context")))
native_gui_power_media_context_prefix volatile native_mp3_ram_context;
__attribute__((used,aligned(1),section(".bss.native_mp3_ram_reset_before_point")))
unsigned char volatile native_mp3_ram_reset_before_point;
__attribute__((used,aligned(4),section(".bss.native_mp3_ram_down")))
mp3_point volatile native_mp3_ram_down;
__attribute__((used,aligned(1),section(".bss.native_mp3_ram_reset_after_point")))
unsigned char volatile native_mp3_ram_reset_after_point;
__attribute__((used,aligned(4),section(".bss.native_mp3_ram_pressed")))
unsigned volatile native_mp3_ram_pressed;
__attribute__((used,aligned(1),section(".bss.native_mp3_ram_drag")))
unsigned char volatile native_mp3_ram_drag;
__attribute__((used,aligned(4),section(".bss.native_mp3_ram_selection")))
mp3_selection_state volatile native_mp3_ram_selection;
__attribute__((used,aligned(4),section(".bss.native_mp3_ram_setup")))
mp3_setup_state volatile native_mp3_ram_setup;
__attribute__((used,aligned(1),section(".bss.native_mp3_ram_setup_painted")))
unsigned char volatile native_mp3_ram_setup_painted;
__attribute__((used,aligned(4),section(".bss.native_mp3_ram_setup_down")))
mp3_point volatile native_mp3_ram_setup_down;
__attribute__((used,aligned(4),section(".bss.native_mp3_ram_edit_title")))
char volatile native_mp3_ram_edit_title[1024];
__attribute__((used,aligned(4),section(".bss.native_mp3_ram_edit_list")))
unsigned volatile native_mp3_ram_edit_list;
__attribute__((used,aligned(1),section(".bss.native_mp3_ram_edit_kind")))
unsigned char volatile native_mp3_ram_edit_kind;
__attribute__((used,aligned(4),section(".bss.native_mp3_ram_edit")))
mp3_edit_state volatile native_mp3_ram_edit;
__attribute__((used,aligned(4),section(".bss.native_mp3_ram_display")))
mp3_display_state volatile native_mp3_ram_display;
__attribute__((used,aligned(1),section(".bss.native_mp3_ram_config_changed")))
unsigned char volatile native_mp3_ram_config_changed;
__attribute__((used,aligned(4),section(".bss.native_mp3_ram_edit_path")))
char volatile native_mp3_ram_edit_path[1024];
__attribute__((used,aligned(4),section(".bss.native_mp3_ram_skin")))
mp3_skin_state volatile native_mp3_ram_skin;
__attribute__((used,aligned(4),section(".bss.native_mp3_ram_font")))
TextLogFont * volatile native_mp3_ram_font;
__attribute__((used,aligned(1),section(".bss.native_mp3_ram_reset_after_font")))
unsigned char volatile native_mp3_ram_reset_after_font;
__attribute__((used,aligned(4),section(".bss.native_mp3_ram_ui")))
mp3_controls_ref volatile native_mp3_ram_ui;
__attribute__((used,aligned(4),section(".bss.native_mp3_ram_media")))
mp3_context volatile native_mp3_ram_media;
__attribute__((used,aligned(4),section(".bss.native_mp3_ram_secondary")))
unsigned volatile native_mp3_ram_secondary;
