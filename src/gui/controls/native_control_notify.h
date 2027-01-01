/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_CONTROL_NOTIFY_H
#define NATIVE_CONTROL_NOTIFY_H
#include "native_window_fields.h"
enum {
    GUI_NOTIFY_COMMAND=0x120,
    GUI_EDIT_CLICKED=1,
    GUI_TREE_SELCHANGE=1,
    GUI_TREE_DELETEITEM=2,
    GUI_TREE_CLICKED=7
};
/* Both control procedures fetch the low halfword of the 32-bit id.
 * Keep that volatile halfword access after the GetParent call. */
static inline __attribute__((always_inline)) unsigned gui_notify_parameter(unsigned control,unsigned code)
{
    unsigned id=*(volatile unsigned short *)GUI_WINDOW_ADDR(control,id);
    return id|(code<<16);
}
#endif
