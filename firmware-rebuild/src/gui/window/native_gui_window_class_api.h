/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_WINDOW_CLASS_API_H
#define NATIVE_GUI_WINDOW_CLASS_API_H

/* The public entry points only forward a descriptor to the desktop. The
 * caller owns the descriptor, while the class registry owns its own record.
 * The SDK defines this tag in guiWindow.h. The internal data view and its
 * 24-byte layout checks live in native_gui_class_records.h. */
struct T_GUI_WndClass;
unsigned native_gui_RegisterWindowClass(struct T_GUI_WndClass *);
unsigned native_gui_UnregisterWindowClass(const signed char *);
unsigned native_gui_GetWindowClassInfo(struct T_GUI_WndClass *);
unsigned native_gui_SetWindowClassInfo(const struct T_GUI_WndClass *);

/* opMask bits in T_GUI_WndClass. This firmware does not transfer a cursor. */
enum NativeClassOperationMask {
    BBK_COP_STYLE   = 0x0001,
    BBK_COP_HCURSOR = 0x0002,
    BBK_COP_BKCOLOR = 0x0004,
    BBK_COP_WINPROC = 0x0008,
    BBK_COP_ADDDATA = 0x0010
};

/* wParam of MSG_CTRLCLASSDATAOP. The native receiver uses read for 1
 * and writes on every other value. The SDK write entry supplies 2. */
enum NativeClassOperation {
    NATIVE_CLASS_GET_INFO = 1,
    NATIVE_CLASS_SET_INFO = 2
};
#endif
