/* SPDX-License-Identifier: Apache-2.0 - factory launcher consumer contracts. */
#ifndef NATIVE_LAUNCHER_H
#define NATIVE_LAUNCHER_H
#include "native_sprintf.h"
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
#include "native_gui_window_calls.h"
#include "native_gui_message_calls.h"
#include "native_gui_image_area.h"
#include "native_runtime_bytes.h"
int native_fs_read_cluster(int,unsigned short,unsigned long,void*);
#include "native_gui_messagebox_api.h"
#include "native_gui_system_actions.h"
int native_launcher_CheckReviewReminder(void);
unsigned native_launcher_backend_return_condition(void);
#include "native_gui_help.h"
#include "native_heap_statistics.h"
/* Legacy caller supplies a diagnostic label; the actual procedure ignores
 * that word and refreshes the heap counters. Preserve its normal C call. */
static inline void native_launcher_backend_trace(unsigned ignored)
{(void)ignored;(void)native_heap_GetFreeBytes();}
void native_launcher_backend_audio(unsigned);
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
