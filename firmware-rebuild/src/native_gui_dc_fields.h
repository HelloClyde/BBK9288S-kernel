/* SPDX-License-Identifier: Apache-2.0
 * The private screen, window and memory contexts share this attribute
 * block. Coordinates are signed. Colour values, handles and saved
 * registers are accessed as full C33 words. Offsets 36 and 40 are only
 * known to be cleared by the creator; their further use is unknown.
 */
#ifndef NATIVE_GUI_DC_FIELDS_H
#define NATIVE_GUI_DC_FIELDS_H
#include "native_gui_rectangles.h"
struct NativeGuiDcFields {
    unsigned background, background_mode, brush_type, brush_colour;
    unsigned field36, field40;
    unsigned pen_type, pen_colour;
    int pen_x, pen_y;
    unsigned client;
    native_gui_rectangle bounds;
    unsigned text_colour, font, tab_stop;
    int text_x, text_y, character_extra, above_extra, below_extra;
    unsigned map_mode;
    int viewport_x, viewport_y, viewport_width, viewport_height;
    int logical_x, logical_y, logical_width, logical_height;
};
struct NativeGuiDcPrefix {
    unsigned type, flags, busy, window, gc;
    struct NativeGuiDcFields fields;
};
/* Addresses stay numeric on the C33 text paths which also accept
 * application handles. Existing signed/unsigned volatile accessors keep
 * each transaction width and each access order. A zero HDC uses screen. */
#define BBK_DC_SCREEN_ADDR 0x2292a08u
#define BBK_DC_PREFIX(m) __builtin_offsetof(struct NativeGuiDcPrefix,m)
#define BBK_DC_AT(m) BBK_DC_PREFIX(fields.m)
#define BBK_DC_LOGICAL sizeof(struct NativeGuiDcPrefix)
#define BBK_DC_LOGICAL_HEAD (BBK_DC_LOGICAL+sizeof(native_gui_rectangle))
#define BBK_DC_NODE_NEXT sizeof(native_gui_rectangle)
_Static_assert(sizeof(struct NativeGuiDcFields)==128 && BBK_DC_PREFIX(fields)==20 &&
               BBK_DC_PREFIX(flags)==4 && BBK_DC_PREFIX(gc)==16,"device context attributes");
_Static_assert(BBK_DC_AT(background)==20 && BBK_DC_AT(brush_colour)==32 &&
               BBK_DC_AT(pen_colour)==48 && BBK_DC_AT(pen_y)==56,"pen and brush");
_Static_assert(BBK_DC_AT(client)==60 && BBK_DC_AT(bounds)==64 &&
               BBK_DC_AT(bounds.bottom)==76,"client bounds");
_Static_assert(BBK_DC_AT(text_colour)==80 && BBK_DC_AT(font)==84 &&
               BBK_DC_AT(tab_stop)==88 && BBK_DC_AT(text_x)==92 &&
               BBK_DC_AT(character_extra)==100 && BBK_DC_AT(below_extra)==108,"font and metrics");
_Static_assert(BBK_DC_AT(map_mode)==112 && BBK_DC_AT(viewport_x)==116 &&
               BBK_DC_AT(viewport_width)==124 && BBK_DC_AT(logical_x)==132 &&
               BBK_DC_AT(logical_height)==144,"coordinate mapping");
_Static_assert(BBK_DC_LOGICAL==148 && BBK_DC_LOGICAL_HEAD==164 && BBK_DC_NODE_NEXT==16,"clip query offsets");
#endif
