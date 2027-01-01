/* SPDX-License-Identifier: Apache-2.0
 * These three launcher handles are the exact array excluded by the desktop
 * focus walker. The IME's pinned window belongs to a separate desktop slot.
 * Keep volatile reads at their individual call sites, including re-reads
 * after sending a synchronous message. */
#ifndef NATIVE_SHELL_WINDOWS_H
#define NATIVE_SHELL_WINDOWS_H
extern volatile unsigned native_gui_desk_excluded[3],native_gui_desk_pinned;
enum { SHELL_STATUS_INDEX, SHELL_HOME_INDEX, SHELL_START_INDEX };
#define BBK_SHELL_WINDOWS (*(__typeof__(native_gui_desk_excluded) *)0x2380668u)
#define BBK_STATUS_WINDOW BBK_SHELL_WINDOWS[SHELL_STATUS_INDEX]
#define BBK_HOME_WINDOW BBK_SHELL_WINDOWS[SHELL_HOME_INDEX]
#define BBK_START_WINDOW BBK_SHELL_WINDOWS[SHELL_START_INDEX]
#define BBK_PINNED_WINDOW (*(__typeof__(native_gui_desk_pinned) *)0x22931e8u)
_Static_assert(sizeof(BBK_SHELL_WINDOWS)==12 && sizeof(BBK_PINNED_WINDOW)==4,
               "desktop window slots");
_Static_assert(SHELL_HOME_INDEX*sizeof(unsigned)==4 && SHELL_START_INDEX*sizeof(unsigned)==8,
               "desktop handle offsets");
#endif
