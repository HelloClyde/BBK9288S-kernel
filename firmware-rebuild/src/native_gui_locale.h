/* SPDX-License-Identifier: Apache-2.0
 * Native system menu and message-box labels, initialized by the RAM copy.
 * Index 20 in the original table is a null sentinel. The GB table has two
 * identical "Ignore" entries at 18 and 19 and "About" at 20. Keep the
 * resulting factory lookup for "About GUI..." unchanged.
 */
#ifndef NATIVE_GUI_LOCALE_H
#define NATIVE_GUI_LOCALE_H
enum { NATIVE_GUI_LABEL_SLOTS = 21 };
typedef const unsigned char *NativeGuiLabel;
typedef NativeGuiLabel volatile *NativeGuiLabelTable;
extern NativeGuiLabel volatile native_gui_locale_original[NATIVE_GUI_LABEL_SLOTS];
extern NativeGuiLabel volatile native_gui_locale_gb[NATIVE_GUI_LABEL_SLOTS];
extern NativeGuiLabelTable volatile native_gui_locale_active;
#endif
