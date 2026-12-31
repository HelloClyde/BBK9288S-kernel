/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_DICTIONARY_VIEW_MESSAGES_H
#define NATIVE_DICTIONARY_VIEW_MESSAGES_H
#include "native_status_messages.h"

/* guiExt.h assigns these relative to MSG_USER. The last notification
 * is private to the viewer: the observed pair brackets a word lookup. */
enum NativeDictionaryViewMessage {
    BBK_MSG_HOTKEY=BBK_MSG_USER-2,
    BBK_MSG_DV_SETTEXT=BBK_MSG_USER+10,
    BBK_MSG_DV_ALLSCREEN=BBK_MSG_USER+11,
    BBK_MSG_DV_FONTSET=BBK_MSG_USER+12,
    BBK_MSG_DV_CTRL_WORD=BBK_MSG_USER+14,
    DV_NOTIFY_LOOKUP_ACTIVE=BBK_MSG_USER+59
};
#endif
