/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_TOOLBAR_API_H
#define NATIVE_GUI_TOOLBAR_API_H
#include <stddef.h>
#include "native_gui_control_messages.h"

enum NativeToolbarStyle {
    BBK_STY_TB_BMP_16X16=0,
    BBK_STY_TB_BMP_32X32=1,
    BBK_STY_TB_BMP_CUSTOM=2,
    BBK_STY_TB_USEBKBMP=4
};
enum NativeToolbarMessage {
    BBK_MSG_TB_ADDITEM=0xfe00,
    BBK_MSG_TB_ENABLE=0xfe01,
    BBK_MSG_TB_DISABLE=0xfe02
};
enum NativeToolbarItemType {
    BBK_TYPE_BARITEM=1,
    BBK_TYPE_BMPITEM=2,
    BBK_TYPE_TEXTITEM=3
};
enum NativeToolbarResult { BBK_TB_ERRSPACE=-2 };

/* MSG_TB_ADDITEM uses lParam. The factory reads only position, id, type,
 * bitmap and caption. It initializes the private hint to an empty string. */
typedef struct native_toolbar_item_input {
    int position,id,type;
    T_GUI_Bitmap *bitmap;
    const signed char *hint,*caption;
    unsigned additional;
} ToolbarItemInput;
_Static_assert(sizeof(ToolbarItemInput)==28 &&
               offsetof(ToolbarItemInput,bitmap)==12 &&
               offsetof(ToolbarItemInput,caption)==20 &&
               offsetof(ToolbarItemInput,additional)==24,"Toolbar SDK item input");
#endif
