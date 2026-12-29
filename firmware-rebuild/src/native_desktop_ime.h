/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_DESKTOP_IME_H
#define NATIVE_DESKTOP_IME_H
#include "native_desktop_messages.h"
#include "native_default_window_protocol.h"
enum { TARGET_MSG_IME_SETTARGET=0x158, TARGET_WS_EX_TOPMOST=8 };
/* Local results returned by the original desktop command handlers. */
enum NativeDesktopImeResult {
    DESKTOP_IME_ALREADY_PINNED=-15,
    DESKTOP_IME_OWNER_MISMATCH=-16,
    DESKTOP_IME_NOT_REGISTERED=-17
};
#include "native_window_fields.h"
#endif
