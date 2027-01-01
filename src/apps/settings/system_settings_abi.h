/* SPDX-License-Identifier: Apache-2.0 */
#ifndef SYSTEM_SETTINGS_ABI_H
#define SYSTEM_SETTINGS_ABI_H
#include "native_calibration_api.h"
#include "native_subsystems.h"
#include "native_recovered_calls.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define U32(a) (*(volatile unsigned *)(unsigned)(a))
#define U16(a) (*(volatile unsigned short *)(unsigned)(a))
#define U8(a) (*(volatile unsigned char *)(unsigned)(a))
#include "native_gui_lifecycle.h"
#include "native_gui_listbox_options.h"

/* One index selects the icon, menu text, caption, and bitmap/help pair.
 * Calibration has its own modal loop. The reminder uses the original
 * GetLanguage / SetLanguage accessors for its on/off preference. */
enum SettingsPage {
    PREF_BACKLIGHT = 0,
    PREF_BRIGHTNESS = 1,
    PREF_CALIBRATE = 2,
    PREF_BROWSE = 3,
    PREF_VOLUME = 4,
    PREF_SHUTDOWN = 5,
    PREF_STANDBY = 6,
    PREF_KEY_TONE = 7,
    PREF_HANDWRITING = 8,
    PREF_REMINDER = 9,
    PREF_VERSION = 10,
    PREF_PAGE_COUNT = 11
};
enum SettingsMessage {
    PREF_MSG_KEYUP = BBK_MSG_KEYUP,
    PREF_MSG_HELP = BBK_MSG_HELP,
    PREF_MSG_LOAD_TEXT = 0x080a
};

typedef native_gui_main_create SettingsCreate;
#include "native_gui_message_calls.h"
#include "native_gui_window_calls.h"
#include "native_gui_text_calls.h"
unsigned native_runtime_malloc(unsigned);
void native_runtime_free(unsigned);
#include "native_gui_help.h"
static inline void settings_backend_Help(unsigned window,unsigned text)
{native_gui_Help((int)window,(unsigned char*)text);}
int native_settings_MainProc(int,int,unsigned,unsigned);
int native_settings_OptionsProc(int,int,unsigned,unsigned);
unsigned native_settings_RunOptions(unsigned,unsigned);
void native_settings_BuildMain(SettingsCreate *);
void native_settings_BuildOptions(SettingsCreate *,unsigned,unsigned);
int native_settings_RunMain(int);
#endif
