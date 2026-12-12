/* SPDX-License-Identifier: Apache-2.0 - factory launcher consumer contracts. */
#ifndef NATIVE_LAUNCHER_H
#define NATIVE_LAUNCHER_H
#include "basic_controls_abi.h"
#include "native_gui_lifecycle.h"
#include "native_gui_focus.h"
#include "native_runtime_integer.h"
#include "native_registry.h"
#include "fs_enumeration_abi.h"
#include "fs_path_abi.h"
#define LAUNCH_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define L_W(a) (*(volatile unsigned*)(unsigned)(a))
#define L_B(a) (*(volatile unsigned char*)(unsigned)(a))
#define L_S(a) (*(volatile short*)(unsigned)(a))
#define L_ADDR(p) ((unsigned)(p))
typedef struct {int position;unsigned string,flags,icon;} launcher_list_item;
typedef struct {char title[32],filename[260];unsigned char icon[528];} launcher_download;
_Static_assert(sizeof(launcher_list_item)==16 && offsetof(launcher_list_item,icon)==12,"list item ABI");
_Static_assert(sizeof(launcher_download)==820 && offsetof(launcher_download,icon)==292,"downloaded row ABI");
unsigned native_gui_CreateWindowEx(unsigned,unsigned,unsigned,unsigned,unsigned,int,int,int,int,unsigned,unsigned);
unsigned native_gui_GetDlgItem(unsigned,unsigned);
int native_gui_DefaultMainWinProc(int,int,unsigned,unsigned);
#include "native_gui_image_area.h"
static inline void native_gui_backend_DrawBitmap(unsigned a0,unsigned a1,unsigned a2,unsigned a3,unsigned a4,unsigned a5)
{native_gui_PutImageArea((int)a0,(int)a1,(int)a2,(int)a3,(int)a4,(unsigned char*)a5);}
unsigned native_runtime_strcat(unsigned,unsigned);
int native_fs_read_cluster(int,unsigned short,unsigned long,void*);
/* Unrecovered assembly services. These named boundary contracts come from
 * the actual live argument/consumer ABI, not a generic four-argument cast. */
unsigned native_launcher_backend_access_mask(void);
unsigned char native_launcher_backend_download_enabled(void);
int native_launcher_backend_format(unsigned destination,unsigned format,...);
#include "native_gui_messagebox_api.h"
static inline int native_launcher_backend_MessageBox(unsigned w,unsigned t,unsigned c,unsigned s)
{return native_gui_MessageBox((int)w,(const signed char*)t,(const signed char*)c,s);}
#include "native_gui_system_actions.h"
static inline void native_launcher_backend_task_window(unsigned w){(void)native_gui_WaitPainted((int)w);}
void native_launcher_backend_input_reset(void);
void native_launcher_backend_attach_window(unsigned);
void native_launcher_backend_refresh_resources(void);
unsigned native_launcher_backend_boot_warning(void);
unsigned native_launcher_backend_return_condition(void);
void native_launcher_backend_shell_activate(unsigned);
void native_launcher_backend_return_home(unsigned);
#include "native_gui_help.h"
/* Legacy launcher stores handles/text as raw words. Convert them at the
 * ordinary C call boundary to the genuine SDK Help1 signature. */
static inline void native_launcher_backend_window_image(unsigned window,unsigned text)
{native_gui_Help((int)window,(unsigned char*)text);}
#include "native_heap_statistics.h"
/* Legacy caller supplies a diagnostic label; the actual procedure ignores
 * that word and refreshes the heap counters. Preserve its normal C call. */
static inline void native_launcher_backend_trace(unsigned ignored)
{(void)ignored;(void)native_heap_GetFreeBytes();}
void native_launcher_backend_audio(unsigned);
void native_launcher_backend_device_mode(unsigned char);
void native_launcher_backend_load_program(unsigned,unsigned);
void native_launcher_visibility(unsigned,unsigned);
void native_launcher_empty_hook(void);
unsigned native_launcher_create_list(unsigned);
void native_launcher_select_category(unsigned,unsigned,unsigned);
void native_launcher_populate_builtin(unsigned,unsigned);
void native_launcher_filter_builtin(void);
void native_launcher_scan_downloaded(void);
void native_launcher_populate_downloaded(unsigned,unsigned);
void native_launcher_draw_tabs(void);
int native_home_proc(int,int,unsigned,unsigned);
void native_launcher_main_create(volatile native_gui_main_create*);
void native_launcher_select_entry(unsigned,unsigned);
unsigned native_launcher_enqueue(unsigned,unsigned,unsigned);
int native_launcher_grid_hit(int,int,int,int,int,int,int,int,int,int,int);
#endif
