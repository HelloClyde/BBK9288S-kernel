/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_LAUNCHER_SELECTION_H
#define NATIVE_LAUNCHER_SELECTION_H
/* Keep committed category separate from the pen's temporary preview.
 * The settings and calibration loops publish even a failed window
 * creation before checking for -1. The launcher clears that handle
 * at startup. The last word is only read in the stock close path. */
extern volatile unsigned native_launcher_category;
extern volatile unsigned native_launcher_return_home;
extern volatile unsigned native_launcher_settings_window;
extern volatile unsigned native_launcher_close_window;
#endif
