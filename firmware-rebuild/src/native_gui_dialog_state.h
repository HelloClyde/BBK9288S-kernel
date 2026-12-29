/* SPDX-License-Identifier: Apache-2.0
 * Window menu and modal captions index the original translation table.
 * Keep the assigned indices independent of the current display language.
 */
#ifndef NATIVE_GUI_DIALOG_STATE_H
#define NATIVE_GUI_DIALOG_STATE_H
#include "native_gui_locale.h"

enum NativeGuiDialogLabel {
    GUI_LABEL_OPERATIONS=5, GUI_LABEL_MINIMIZE, GUI_LABEL_MAXIMIZE,
    GUI_LABEL_RESTORE, GUI_LABEL_CLOSE, GUI_LABEL_OK, GUI_LABEL_NEXT,
    GUI_LABEL_CANCEL, GUI_LABEL_PREVIOUS, GUI_LABEL_YES, GUI_LABEL_NO,
    GUI_LABEL_ABORT, GUI_LABEL_RETRY, GUI_LABEL_IGNORE
};
_Static_assert(GUI_LABEL_IGNORE==18 && GUI_LABEL_IGNORE<NATIVE_GUI_LABEL_SLOTS,
               "system and dialog labels");

extern volatile unsigned char native_gui_messagebox_auto_close;
extern volatile unsigned char native_gui_messagebox_deferred;
extern volatile unsigned char native_gui_messagebox_busy;
extern volatile unsigned native_gui_messagebox_timer_result;
extern volatile unsigned native_gui_messagebox_hook;
#endif

