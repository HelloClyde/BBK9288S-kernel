/* SPDX-License-Identifier: Apache-2.0
 * Original guiGdi.h DrawText flags shared by static and button controls. */
#ifndef NATIVE_DRAW_TEXT_FORMAT_H
#define NATIVE_DRAW_TEXT_FORMAT_H
enum NativeButtonTextFormat {
    BBK_DT_CENTER=0x01,
    BBK_DT_RIGHT=0x02,
    BBK_DT_VCENTER=0x04,
    BBK_DT_BOTTOM=0x08,
    BBK_DT_WORDBREAK=0x10,
    BBK_DT_SINGLELINE=0x20,
    BBK_DT_EXPANDTABS=0x40,
    BBK_DT_CALCRECT=0x0400,
    BBK_DT_NOPREFIX=0x0800
};
#endif
