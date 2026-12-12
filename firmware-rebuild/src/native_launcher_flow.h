/* SPDX-License-Identifier: Apache-2.0 - loader/daily-tip/USB-panel contracts. */
#ifndef NATIVE_LAUNCHER_FLOW_H
#define NATIVE_LAUNCHER_FLOW_H
#include "native_launcher.h"
/* New consumers use the provider's real narrow SDK interfaces. */
unsigned native_settings_SetLanguage(unsigned char,unsigned);
unsigned char native_settings_GetLanguage(void);
unsigned native_backlight_set(unsigned);
unsigned launcher_flow_backend_ime_open(int);
void launcher_flow_backend_ime_close(void);
void launcher_flow_backend_usb_poll(void);
void launcher_flow_backend_connection_action(void);
unsigned native_gui_SetTimer(unsigned,unsigned,unsigned);
unsigned native_gui_KillTimer(unsigned,unsigned);
int native_gui_backend_BasicTextOutLen(int,int,int,const signed char*,int);
int launcher_flow_backend_unregister_hook(int);
unsigned native_gui_IsWindowVisible(unsigned);
unsigned native_gui_TranslateMessage(native_message*);
#define FLOW_FN(n) __attribute__((used,noinline,section(".c_" #n)))
typedef struct {
    unsigned char id[4];unsigned long size,file_size;unsigned char type[4];
    unsigned long project,os_version,revision;unsigned char attributes[4];
    unsigned char error[32],company[16];unsigned long magic,app_version;
    unsigned char reserved[40];
} launcher_exe_block1;
typedef struct {
    unsigned char id[4];unsigned long size,big_icon_offset,big_icon_size,small_icon_offset,small_icon_size;
    unsigned long code_offset,code_size,resource_offset,resource_size,data_offset,data_size;
    unsigned char title[80];
} launcher_exe_block2;
typedef struct {launcher_exe_block1 first;launcher_exe_block2 second;} launcher_exe_header;
_Static_assert(sizeof(launcher_exe_header)==256,"factory ExeFileHead");
_Static_assert(offsetof(launcher_exe_header,first.magic)==80,"header magic");
_Static_assert(offsetof(launcher_exe_header,first.os_version)==20,"required OS version");
_Static_assert(offsetof(launcher_exe_header,first.attributes)==28,"executable bit");
_Static_assert(offsetof(launcher_exe_header,second.code_offset)==152,"payload CodeOffset");
unsigned native_launcher_os_version(void);
int native_launcher_validate_file(const char *path);
int native_launcher_run_file(const char *path,int parameter);
/* Real C compatibility entities for frozen caller contracts. They are
 * support only, not additional recovered factory entries. */
void native_launcher_compat_load_program(unsigned,unsigned);
void native_launcher_compat_return_home(unsigned);
void native_launcher_compat_shell_activate(unsigned);
int native_launcher_daily_tip_proc(int,int,unsigned,unsigned);
void native_launcher_daily_tip_create(volatile native_gui_main_create*,unsigned);
int native_launcher_show_daily_tip(unsigned);
int native_launcher_usb_panel_proc(int,int,unsigned,unsigned);
void native_launcher_usb_panel_create(volatile native_gui_main_create*);
void native_launcher_usb_panel_gate(unsigned);
void native_launcher_gui_gate_open(void);
void native_launcher_gui_gate_close(void);
int native_launcher_restore_input(void);
int native_launcher_spaced_grid_hit(int,int,int,int,int,int,int,int,int,int,int);
typedef struct {short x,y;} launcher_point16;
_Static_assert(sizeof(launcher_point16)==4 && offsetof(launcher_point16,y)==2,"factory halfword point");
launcher_point16 *native_launcher_cell_origin(launcher_point16*,unsigned,int,int,int,int,int,int,int);
void native_launcher_backlight_notify(unsigned);
#endif
