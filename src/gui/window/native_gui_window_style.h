/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_WINDOW_STYLE_H
#define NATIVE_GUI_WINDOW_STYLE_H

/* guiWindow.h, style. The two low bits below select group and tab
 * navigation on child controls, but box buttons on top-level windows. */
enum NativeGuiControlStyle {
    BBK_WS_CHILD      = 0x40000000,
    BBK_WS_CAPTION    = 0x20000000,
    BBK_WS_SYSMENU    = 0x10000000,
    BBK_WS_VISIBLE    = 0x08000000,
    BBK_WS_DISABLED   = 0x04000000,
    BBK_WS_BORDER     = 0x00400000,
    BBK_WS_THICKFRAME = 0x00200000,
    BBK_WS_THINFRAME  = 0x00100000,
    BBK_WS_VSCROLL    = 0x00080000,
    BBK_WS_HSCROLL    = 0x00040000,
    BBK_WS_GROUP      = 0x00020000,
    BBK_WS_TABSTOP    = 0x00010000
};

/* exstyle is a separate word. Its control-as-main-window bit shares
 * the numeric value of WS_CHILD on the standard style word. */
enum NativeGuiExtendedWindowStyle {
    BBK_WS_EX_USEPRIVATECDC = 0x00000002,
    BBK_WS_EX_CTRLASMAINWIN = 0x40000000
};

/* A control requests its private drawing context from class style.
 * A main window makes this choice in its extended instance style. */
enum NativeGuiClassStyle { BBK_CS_OWNDC = 0x0020 };

#endif
