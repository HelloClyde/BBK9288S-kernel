/* SPDX-License-Identifier: Apache-2.0
 * The three IME readers compare left, right, top, bottom in this order
 * and include the final pixel on every edge. Keep the short-circuit
 * sequence and signed volatile word loads when a hit is rejected.
 */
#ifndef NATIVE_GUI_HIT_TEST_H
#define NATIVE_GUI_HIT_TEST_H
#include "native_gui_rectangles.h"
#define GUI_RECT_ADDR(base,member) ((base)+__builtin_offsetof(native_gui_rectangle,member))
_Static_assert(GUI_RECT_ADDR(0,left)==0 && GUI_RECT_ADDR(0,right)==8 &&
               GUI_RECT_ADDR(0,top)==4 && GUI_RECT_ADDR(0,bottom)==12,
               "inclusive screen coordinates");
static inline __attribute__((always_inline))
int native_gui_hit_inclusive(unsigned area,int x,int y)
{
    return x>=*(volatile int*)GUI_RECT_ADDR(area,left)
        && x<=*(volatile int*)GUI_RECT_ADDR(area,right)
        && y>=*(volatile int*)GUI_RECT_ADDR(area,top)
        && y<=*(volatile int*)GUI_RECT_ADDR(area,bottom);
}
#endif
