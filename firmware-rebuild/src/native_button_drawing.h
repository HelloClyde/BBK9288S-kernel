/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_BUTTON_DRAWING_H
#define NATIVE_BUTTON_DRAWING_H
#include "native_button_progress_protocol.h"

enum NativeButtonDrawingStyle {
    BBK_STY_BTN_TEXT=0,
    BBK_STY_BTN_LEFTTEXT=0x20,
    BBK_STY_BTN_LEFT=0x0100,
    BBK_STY_BTN_RIGHT=0x0200,
    BBK_STY_BTN_CENTER=0x0300,
    BBK_STY_BTN_TOP=0x0400,
    BBK_STY_BTN_BOTTOM=0x0800,
    BBK_STY_BTN_VCENTER=0x0c00,
    BBK_STY_BTN_ALIGNMASK=0x0f00,
    BBK_STY_BTN_PUSHLIKE=0x1000,
    BBK_STY_BTN_MULTLINE=0x2000
};
enum NativeButtonTextFormat {
    BBK_DT_CENTER=0x01,
    BBK_DT_RIGHT=0x02,
    BBK_DT_VCENTER=0x04,
    BBK_DT_BOTTOM=0x08,
    BBK_DT_WORDBREAK=0x10,
    BBK_DT_SINGLELINE=0x20,
    BBK_DT_CALCRECT=0x0400
};

/* Measurement and painting use the same flags. Preserve the stock comparison
 * of the whole alignment field. A mixed horizontal and vertical value falls
 * through with zero flags, even when STY_BTN_MULTLINE is set. */
static inline __attribute__((always_inline)) unsigned native_button_text_flags(unsigned style)
{
    unsigned flags=(style&BBK_STY_BTN_MULTLINE)?BBK_DT_WORDBREAK:BBK_DT_SINGLELINE;
    if((style&BBK_STY_BTN_TYPEMASK)<=BBK_STY_BTN_DEFPUSHBUTTON)
        return flags|BBK_DT_CENTER|BBK_DT_VCENTER;
    flags=0;
    unsigned align=style&BBK_STY_BTN_ALIGNMASK;
    if(align==BBK_STY_BTN_LEFT)flags=BBK_DT_WORDBREAK;
    else if(align==BBK_STY_BTN_RIGHT)flags=BBK_DT_WORDBREAK|BBK_DT_RIGHT;
    else if(align==BBK_STY_BTN_CENTER)flags=BBK_DT_WORDBREAK|BBK_DT_CENTER;
    if(align==BBK_STY_BTN_TOP)flags=BBK_DT_SINGLELINE;
    else if(align==BBK_STY_BTN_BOTTOM)flags=BBK_DT_SINGLELINE|BBK_DT_BOTTOM;
    else if(align==BBK_STY_BTN_VCENTER)flags=BBK_DT_SINGLELINE|BBK_DT_VCENTER;
    return flags;
}
enum NativeButtonAtlas {
    BUTTON_MARK_WIDTH=14,
    BUTTON_MARK_HEIGHT=13,
    BUTTON_MARK_OFF_X=0,
    BUTTON_MARK_ON_X=BUTTON_MARK_WIDTH,
    BUTTON_MARK_SHADED_X=2*BUTTON_MARK_WIDTH,
    BUTTON_MARK_PRESSED_ON_X=3*BUTTON_MARK_WIDTH,
    BUTTON_MARK_DISABLED_ON_X=4*BUTTON_MARK_WIDTH,
    BUTTON_MARK_CHECK_Y=0,
    BUTTON_MARK_RADIO_Y=BUTTON_MARK_HEIGHT
};
#endif
