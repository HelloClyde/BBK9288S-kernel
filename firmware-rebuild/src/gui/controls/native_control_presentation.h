/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_CONTROL_PRESENTATION_H
#define NATIVE_CONTROL_PRESENTATION_H
#include "native_window_fields.h"

/* The shared range starts immediately after style, and ends before
 * additional_data. Keep the control-specific pointer types, callback
 * prototypes and halfword notification ids in the enclosing prefixes. */
struct NativeControlPresentation {
    unsigned extra_style,background,menu,icon,system_menu,private_dc;
    unsigned char invalid_region[28];
    unsigned paint_depth,visible_clip,z_node;
    union { unsigned caret,help; } auxiliary;
};
_Static_assert(sizeof(struct NativeControlPresentation)==68,"control presentation size");
#define CONTROL_PRESENTATION_FIELD(member) \
    _Static_assert(offsetof(struct NativeWindowFields,extra_style)+ \
                   offsetof(struct NativeControlPresentation,member)== \
                   offsetof(struct NativeWindowFields,member) && \
                   sizeof(((struct NativeControlPresentation*)0)->member)== \
                   sizeof(((struct NativeWindowFields*)0)->member), \
                   "window/control presentation " #member)
CONTROL_PRESENTATION_FIELD(extra_style);
CONTROL_PRESENTATION_FIELD(background);
CONTROL_PRESENTATION_FIELD(menu);
CONTROL_PRESENTATION_FIELD(icon);
CONTROL_PRESENTATION_FIELD(system_menu);
CONTROL_PRESENTATION_FIELD(private_dc);
CONTROL_PRESENTATION_FIELD(invalid_region);
CONTROL_PRESENTATION_FIELD(paint_depth);
CONTROL_PRESENTATION_FIELD(visible_clip);
CONTROL_PRESENTATION_FIELD(z_node);
CONTROL_PRESENTATION_FIELD(auxiliary.caret);
CONTROL_PRESENTATION_FIELD(auxiliary.help);
#undef CONTROL_PRESENTATION_FIELD
#endif
