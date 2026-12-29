/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_WINDOW_FIELDS_H
#define NATIVE_WINDOW_FIELDS_H
#include <stddef.h>
#include "native_scrollbar_state.h"

/* Offset model, not an allocation type. The desktop also sees partially
 * constructed windows. Keep the original unsigned address arithmetic, the
 * access width and the order of reads before testing a window's kind. */
/* Private 16-bit fields at offsets 0 and 2. Both classes carry the same
 * tag. The kind chooses the link layout at the end of the allocation. */
enum NativeWindowIdentity {
    DESKTOP_WINDOW_TAG=1,
    DESKTOP_MAIN_KIND=0x11,
    DESKTOP_CONTROL_KIND=0x12
};

struct NativeWindowBox { int left,top,right,bottom; };
struct NativeWindowFields {
    unsigned short tag,kind;
    struct NativeWindowBox outer,client;
    unsigned style,extra_style;
    unsigned background,menu,icon,system_menu;
    unsigned private_dc;
    unsigned char invalid_region[28];
    unsigned paint_depth,visible_clip,z_node;
    union {
        unsigned caret;
        unsigned help;
    } auxiliary;
    unsigned additional_data;
    unsigned control_state,callback,caption;
    unsigned id;
    native_scrollbar_state vertical,horizontal;
    unsigned owner,parent,first_child;
    /* keyboard_focus and hover are the immediate event destinations.
     * focused_child forms the separate chain used by SetAncestorFocus. */
    unsigned keyboard_focus,hover;
    unsigned focused_child;
    /* A control owns sibling links and a class record at the same offsets
     * as the host and hosted-window links of a main window. */
    union {
        struct { unsigned host,first_hosted,next_hosted,queue; } main;
        struct { unsigned next,previous,class_record; } control;
    } link;
};
#define WINDOW_FIELD_AT(member,offset) \
    _Static_assert(offsetof(struct NativeWindowFields,member)==(offset) && \
                   sizeof(((struct NativeWindowFields *)0)->member)==4, \
                   "native window word " #member)
_Static_assert(offsetof(struct NativeWindowFields,tag)==0 &&
               offsetof(struct NativeWindowFields,kind)==2,"window kind");
WINDOW_FIELD_AT(outer.left,4);
WINDOW_FIELD_AT(outer.top,8);
WINDOW_FIELD_AT(outer.right,12);
WINDOW_FIELD_AT(outer.bottom,16);
WINDOW_FIELD_AT(client.left,20);
WINDOW_FIELD_AT(client.top,24);
WINDOW_FIELD_AT(client.right,28);
WINDOW_FIELD_AT(client.bottom,32);
WINDOW_FIELD_AT(style,36);
WINDOW_FIELD_AT(extra_style,40);
WINDOW_FIELD_AT(background,44);
WINDOW_FIELD_AT(menu,48);
WINDOW_FIELD_AT(icon,52);
WINDOW_FIELD_AT(system_menu,56);
WINDOW_FIELD_AT(private_dc,60);
_Static_assert(offsetof(struct NativeWindowFields,invalid_region)==64,"invalidation");
WINDOW_FIELD_AT(paint_depth,92);
WINDOW_FIELD_AT(visible_clip,96);
WINDOW_FIELD_AT(z_node,100);
WINDOW_FIELD_AT(auxiliary.caret,104);
WINDOW_FIELD_AT(auxiliary.help,104);
WINDOW_FIELD_AT(additional_data,108);
WINDOW_FIELD_AT(control_state,112);
WINDOW_FIELD_AT(callback,116);
WINDOW_FIELD_AT(caption,120);
WINDOW_FIELD_AT(id,124);
_Static_assert(offsetof(struct NativeWindowFields,vertical)==128 &&
               offsetof(struct NativeWindowFields,horizontal)==156,
               "embedded vertical and horizontal bars");
WINDOW_FIELD_AT(owner,184);
WINDOW_FIELD_AT(parent,188);
WINDOW_FIELD_AT(first_child,192);
WINDOW_FIELD_AT(keyboard_focus,196);
WINDOW_FIELD_AT(hover,200);
WINDOW_FIELD_AT(focused_child,204);
WINDOW_FIELD_AT(link.main.host,208);
WINDOW_FIELD_AT(link.main.first_hosted,212);
WINDOW_FIELD_AT(link.main.next_hosted,216);
WINDOW_FIELD_AT(link.main.queue,220);
WINDOW_FIELD_AT(link.control.next,208);
WINDOW_FIELD_AT(link.control.previous,212);
WINDOW_FIELD_AT(link.control.class_record,216);
#undef WINDOW_FIELD_AT
#define GUI_WINDOW_ADDR(a,field) ((unsigned)(a)+offsetof(struct NativeWindowFields,field))
#define GUI_SCROLL_ADDR(a,field) ((unsigned)(a)+offsetof(native_scrollbar_state,field))
#define GUI_WINDOW_WORD(window,field) W32((window),offsetof(struct NativeWindowFields,field))
#endif

