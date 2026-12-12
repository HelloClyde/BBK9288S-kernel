/* SPDX-License-Identifier: Apache-2.0
 * Verified ROM prefixes, not complete allocator-owned object definitions. */
#ifndef NATIVE_GUI_OBJECTS_H
#define NATIVE_GUI_OBJECTS_H
#include "native_subsystems.h"
typedef struct {
    native_u16 tag,kind;
    native_u32 outer[4],client[4],style,exstyle,background;
    native_u8 opaque30[12];
    native_addr32 private_dc;
    native_u8 opaque40[0x50-0x40];
    native_addr32 invalid_region_head;
    native_u8 opaque54[0x74-0x54];
    native_proc4 callback;
    native_addr32 caption;
    native_u32 id;
    native_u8 opaque80[0xb8-0x80];
    native_addr32 owner_or_host;
    native_addr32 parent;
    native_addr32 first_child;
    native_u8 opaquec4[12];
    native_addr32 next_sibling;
} native_gui_window_fields;
typedef struct {
    native_u8 opaque00[24];
    native_u32 background_mode,opaque1c,brush_color;
    native_u8 opaque24[80-36];
    native_u32 text_color;
    native_addr32 font;
} native_gui_dc_fields;
_Static_assert(offsetof(native_gui_window_fields,style)==36,"style offset");
_Static_assert(offsetof(native_gui_window_fields,callback)==116,"callback offset");
_Static_assert(offsetof(native_gui_window_fields,invalid_region_head)==80,"invalid region head");
_Static_assert(offsetof(native_gui_window_fields,owner_or_host)==184,"control owner");
_Static_assert(offsetof(native_gui_window_fields,parent)==188,"window parent");
_Static_assert(offsetof(native_gui_window_fields,first_child)==192,"child list offset");
_Static_assert(offsetof(native_gui_window_fields,next_sibling)==208,"sibling offset");
_Static_assert(offsetof(native_gui_dc_fields,font)==84,"DC font offset");
#endif
