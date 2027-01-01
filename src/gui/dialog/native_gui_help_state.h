/* SPDX-License-Identifier: Apache-2.0
 * Both Help windows use one control handle and one caller-owned string.
 * The string is borrowed and is not freed when the help window closes.
 */
#ifndef NATIVE_GUI_HELP_STATE_H
#define NATIVE_GUI_HELP_STATE_H
extern volatile unsigned native_gui_help_child;
extern unsigned char *volatile native_gui_help_text;
#endif
