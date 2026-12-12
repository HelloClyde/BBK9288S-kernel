/* SPDX-License-Identifier: Apache-2.0 */
#ifndef SYSTEM_SETTINGS_ABI_H
#define SYSTEM_SETTINGS_ABI_H
#include "native_subsystems.h"
#include "native_recovered_calls.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define U32(a) (*(volatile unsigned *)(unsigned)(a))
#define U16(a) (*(volatile unsigned short *)(unsigned)(a))
#define U8(a) (*(volatile unsigned char *)(unsigned)(a))
typedef struct SettingsCreate {
    unsigned style,exstyle,caption,menu,icon,host;
    native_proc4 callback;
    int left,top,right,bottom;
    unsigned background,additional;
} SettingsCreate;
_Static_assert(sizeof(SettingsCreate)==52,"MAINWINCREATE ABI");
_Static_assert(offsetof(SettingsCreate,callback)==24,"callback constructor slot");
int native_gui_DefaultMainWinProc(int,int,unsigned,unsigned);
unsigned native_gui_SetFocus(unsigned);
unsigned native_gui_DestroyControl(unsigned);
int native_gui_PostQuitMessage(unsigned);
unsigned native_gui_TranslateMessage(native_message *);
unsigned native_gui_GetSysPixelIndex(unsigned);
unsigned native_gui_CreateWindowEx(unsigned,unsigned,unsigned,unsigned,unsigned,int,int,int,int,unsigned,unsigned);
void native_gui_MainWindowCleanup(unsigned);
unsigned native_gui_ThrowAwayMessages(unsigned);
unsigned native_runtime_malloc(unsigned);
void native_runtime_free(unsigned);
#include "native_gui_help.h"
static inline void settings_backend_Help(unsigned window,unsigned text)
{native_gui_Help((int)window,(unsigned char*)text);}
unsigned settings_backend_092ca(void);
int native_settings_MainProc(int,int,unsigned,unsigned);
int native_settings_OptionsProc(int,int,unsigned,unsigned);
unsigned native_settings_RunOptions(unsigned,unsigned);
void native_settings_BuildMain(SettingsCreate *);
void native_settings_BuildOptions(SettingsCreate *,unsigned,unsigned);
int native_settings_RunMain(int);
#endif
