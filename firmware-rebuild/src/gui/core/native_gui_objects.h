/* SPDX-License-Identifier: Apache-2.0
 * Verified ROM prefixes, not complete allocator-owned object definitions. */
#ifndef NATIVE_GUI_OBJECTS_H
#define NATIVE_GUI_OBJECTS_H
#include "native_subsystems.h"
#include "native_window_fields.h"
#include "native_gui_rectangles.h"

/* The rectangle list is embedded both in the window's invalid region
 * and in the visible clipping state at the tail of a main window.
 * Keep handles as 32-bit addresses here, as in the queue readers. */
typedef struct {
    native_gui_rectangle bound;
    native_addr32 head,tail,heap;
} native_gui_region_fields;
_Static_assert(sizeof(native_gui_region_fields)==28 &&
               offsetof(native_gui_region_fields,head)==16 &&
               offsetof(native_gui_region_fields,heap)==24,"region record");
typedef struct {
    native_u16 tag,kind;
    native_u32 outer[4],client[4],style,exstyle,background;
    native_addr32 menu,icon,system_menu;
    native_addr32 private_dc;
    native_gui_region_fields invalid;
    native_u32 paint_depth;
    native_addr32 visible_clip,z_node;
    union { native_addr32 caret,help; } auxiliary;
    native_u32 additional_data;
    native_addr32 control_state;
    native_proc4 callback;
    native_addr32 caption;
    native_u32 id;
    native_scrollbar_state vertical,horizontal;
    native_addr32 owner_or_host;
    native_addr32 parent;
    native_addr32 first_child;
    native_addr32 keyboard_focus,hover,focused_child;
    native_addr32 next_sibling;
} native_gui_window_fields;
/* Cross-check the address-based and typed paths without changing the
 * signedness or callback type used by either path. */
#define NATIVE_GUI_PAIR(field,model) \
    _Static_assert(offsetof(native_gui_window_fields,field)==offsetof(struct NativeWindowFields,model), \
                   "window offset " #field)
NATIVE_GUI_PAIR(private_dc,private_dc);
NATIVE_GUI_PAIR(callback,callback);
NATIVE_GUI_PAIR(caption,caption);
NATIVE_GUI_PAIR(owner_or_host,owner);
NATIVE_GUI_PAIR(menu,menu);
NATIVE_GUI_PAIR(icon,icon);
NATIVE_GUI_PAIR(system_menu,system_menu);
NATIVE_GUI_PAIR(invalid,invalid_region);
NATIVE_GUI_PAIR(paint_depth,paint_depth);
NATIVE_GUI_PAIR(visible_clip,visible_clip);
NATIVE_GUI_PAIR(z_node,z_node);
NATIVE_GUI_PAIR(auxiliary.caret,auxiliary.caret);
NATIVE_GUI_PAIR(auxiliary.help,auxiliary.help);
NATIVE_GUI_PAIR(additional_data,additional_data);
NATIVE_GUI_PAIR(control_state,control_state);
NATIVE_GUI_PAIR(vertical,vertical);
NATIVE_GUI_PAIR(horizontal,horizontal);
NATIVE_GUI_PAIR(keyboard_focus,keyboard_focus);
NATIVE_GUI_PAIR(hover,hover);
NATIVE_GUI_PAIR(focused_child,focused_child);
NATIVE_GUI_PAIR(next_sibling,link.control.next);
NATIVE_GUI_PAIR(next_sibling,link.main.host);
#undef NATIVE_GUI_PAIR
_Static_assert(offsetof(native_gui_window_fields,style)==36,"style offset");
_Static_assert(offsetof(native_gui_window_fields,callback)==116,"callback offset");
_Static_assert(offsetof(native_gui_window_fields,invalid.head)==80,"invalid region head");
_Static_assert(offsetof(native_gui_window_fields,owner_or_host)==184,"control owner");
_Static_assert(offsetof(native_gui_window_fields,parent)==188,"window parent");
_Static_assert(offsetof(native_gui_window_fields,first_child)==192,"child list offset");
_Static_assert(offsetof(native_gui_window_fields,next_sibling)==208,"sibling offset");
_Static_assert(sizeof(native_gui_window_fields)==212,"window common prefix");
#endif
