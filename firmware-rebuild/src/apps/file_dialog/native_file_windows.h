/* SPDX-License-Identifier: Apache-2.0
 * ROM startup template and writable file-dialog state share the same layout.
 * The diagnostic screen and both file windows use the same initialized row.
 */
#ifndef BBK_NATIVE_FILE_WINDOWS_H
#define BBK_NATIVE_FILE_WINDOWS_H
#include "native_dialog_records.h"
struct FileWindows {
    int diagnostic;
    unsigned keyboard_layout;
    unsigned scan_names[4];
    unsigned path_kind, parent_enabled, filter_match, reserved24, name_filter;
    struct DialogTemplate open;
    struct DialogControl fields[3];
    struct Box upper;
    struct DialogControl alternatives[2];
    struct Box lower;
    struct DialogTemplate other;
    struct DialogControl other_fields[4];
    unsigned char reserved214, reload_pending, reserved216[2];
};
extern volatile struct FileWindows native_filedlg_windows;
#define FD_WINDOWS_BASE 0x238eec4u
#define FD_WINDOWS (*(volatile struct FileWindows *)FD_WINDOWS_BASE)
#define FD_WINDOW_ADDR(m) (FD_WINDOWS_BASE+(unsigned)__builtin_offsetof(struct FileWindows,m))
_Static_assert(sizeof(struct FileWindows)==0x218,"file window startup record");
_Static_assert(FD_WINDOWS_BASE+sizeof(struct FileWindows)==0x238f0dcu,"before settings");
_Static_assert(FD_WINDOW_ADDR(keyboard_layout)==0x238eec8u,"desktop rotation");
_Static_assert(FD_WINDOW_ADDR(scan_names)==0x238eeccu,"scan animation");
_Static_assert(FD_WINDOW_ADDR(path_kind)==0x238eedcu,"directory classifier");
_Static_assert(FD_WINDOW_ADDR(parent_enabled)==0x238eee0u,"parent enabled");
_Static_assert(FD_WINDOW_ADDR(filter_match)==0x238eee4u,"filter mode");
_Static_assert(FD_WINDOW_ADDR(name_filter)==0x238eeecu,"name filter pointer");
_Static_assert(FD_WINDOW_ADDR(open)==0x238eef0u,"file dialog");
_Static_assert(FD_WINDOW_ADDR(open.title)==0x238ef08u,"open/save title");
_Static_assert(FD_WINDOW_ADDR(open.controls)==0x238ef18u,"open controls");
_Static_assert(FD_WINDOW_ADDR(fields)==0x238ef20u,"open control records");
_Static_assert(FD_WINDOW_ADDR(fields[2].x)==0x238ef78u &&
               FD_WINDOW_ADDR(fields[2].height)==0x238ef84u,"list geometry");
_Static_assert(FD_WINDOW_ADDR(upper)==0x238ef98u,"parent hit area");
_Static_assert(FD_WINDOW_ADDR(other)==0x238f008u,"edit name dialog");
_Static_assert(FD_WINDOW_ADDR(other.controls)==0x238f030u,"name control pointer");
_Static_assert(FD_WINDOW_ADDR(other_fields)==0x238f038u,"name controls");
_Static_assert(FD_WINDOW_ADDR(reload_pending)==0x238f0d9u,"selection reload flag");
#endif
