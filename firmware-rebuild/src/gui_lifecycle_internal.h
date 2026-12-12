/* SPDX-License-Identifier: Apache-2.0 */
#ifndef GUI_LIFECYCLE_INTERNAL_H
#define GUI_LIFECYCLE_INTERNAL_H
#include "visible_abi.h"
#include "native_gui_font_lifecycle.h"
#include "native_gui_pixel.h"
#include "native_gui_queue.h"
unsigned native_gui_internal_InitQueue(native_addr32,int);
unsigned native_gui_internal_CleanupQueue(native_addr32);
#define LIFE_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define LIFE_WORD(a) (*(volatile unsigned*)(a))
#define LIFE_BYTE(a) (*(volatile unsigned char*)(a))
unsigned native_gui_InitGUI(void);
void native_gui_TerminateGUI(void);
int native_gui_gal_InitOutput(void);
int native_gui_internal_InitDCSystem(void);
void native_gui_internal_DestroyDCSystem(void);
unsigned native_gui_lifecycle_InitElementColors(void);
unsigned native_gui_lifecycle_InitResources(void);
unsigned native_gui_lifecycle_InitGDIResources(void);
void native_gui_lifecycle_TerminateGDIResources(void);
unsigned native_gui_lifecycle_InitTimers(void);
unsigned native_gui_lifecycle_TerminateTimers(void);
unsigned native_gui_lifecycle_InitInput(void);
void native_gui_lifecycle_TerminateInput(void);
unsigned native_gui_lifecycle_InitMenuPools(void);
void native_gui_lifecycle_TerminateMenuPools(void);
unsigned native_gui_lifecycle_InitDesktop(void);
void native_gui_lifecycle_TerminateDesktopHeaps(void);
unsigned native_gui_lifecycle_InitNotifyHeap(void);
void native_gui_lifecycle_TerminateNotifyHeap(void);
unsigned native_gui_lifecycle_InitDesktopState(void);
void native_gui_lifecycle_InitDesktopCursors(void);
void native_gui_lifecycle_InitDesktopMetrics(void);
unsigned native_gui_lifecycle_InitDesktopConfiguration(void);
unsigned native_gui_lifecycle_InitGlyphBuffer(void);
void native_gui_lifecycle_TerminateGlyphBuffer(void);
unsigned native_gui_lifecycle_InitVBF(void);
void native_gui_lifecycle_TerminateVBF(void);
void native_gui_lifecycle_TerminateRawFonts(void);
void native_gui_lifecycle_ResetFontRegistry(void);
void native_gui_lifecycle_InitializeInputDriver(void);
void native_gui_lifecycle_InputSyncNoop(void);
void native_gui_lifecycle_ResetInputState(void);
void native_gui_lifecycle_TextBackendNoop(void);
/* SDK guiMsg.h T_MSG_IdleHandler: the first argument owns the message ring. */
void native_gui_lifecycle_AcquireEvents(struct T_MSG_MsgQueue*,unsigned);
int native_gui_lifecycle_Printf(const char*,...);
unsigned native_gui_caption_pool_init(void);
void native_gui_caption_pool_terminate(void);
unsigned native_gui_class_family_init(void),native_gui_class_family_terminate(void);
void native_gui_InitBlockDataHeap(volatile BlockHeap*,unsigned,unsigned);
void native_gui_DestroyBlockDataHeap(volatile BlockHeap*);
void native_gui_desk_InitZList(volatile ZList*,BlockHeap*);
void native_gui_desk_InitFilters(void);
unsigned native_runtime_strtoul(const signed char*,signed char**,int);
#endif
