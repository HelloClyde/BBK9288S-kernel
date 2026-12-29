/* SPDX-License-Identifier: Apache-2.0
 * The original API accepts index 31, one beyond the 31 setting words.
 * Exactly that index returns the first palette text address. Both views
 * use one word array to keep the lookup in bounds and preserve that ABI.
 */
#ifndef NATIVE_GUI_METRIC_PALETTE_H
#define NATIVE_GUI_METRIC_PALETTE_H
enum { GUI_WINDOW_METRIC_COUNT=31, GUI_PALETTE_TEXT_COUNT=36 };
extern volatile unsigned native_gui_window_metric_palette[GUI_WINDOW_METRIC_COUNT+GUI_PALETTE_TEXT_COUNT];
/* Startup initializes 36 factory RGB strings. Window color accessors
 * also allow index 36. It retains the preexisting pixel value. */
enum { GUI_ELEMENT_PIXEL_COUNT=37 };
extern volatile unsigned native_gui_element_colors[GUI_ELEMENT_PIXEL_COUNT];
_Static_assert(GUI_PALETTE_TEXT_COUNT+1==GUI_ELEMENT_PIXEL_COUNT,"color initialization range");
#endif
