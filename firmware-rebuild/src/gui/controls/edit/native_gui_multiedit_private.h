/* SPDX-License-Identifier: Apache-2.0 - original MultiEdit private ABI. */
#ifndef NATIVE_GUI_MULTIEDIT_PRIVATE_H
#define NATIVE_GUI_MULTIEDIT_PRIVATE_H
#include "paint_abi.h"
#include "basic_controls_abi.h"
#include "native_gui_edit_support.h"
#include "native_gui_multiedit_metrics.h"
#include "native_gui_caret.h"
#include "native_gui_focus.h"
#include "native_scroll_services.h"
#include "native_gui_fillbox.h"
#define ME_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define ME_I(p,n) (*(volatile int*)((volatile u8*)(p)+(n)))
#define ME_U(p,n) (*(volatile unsigned*)((volatile u8*)(p)+(n)))
#define ME_NODE(p,n) ((volatile NativeMultiEditLine*)ME_U(p,n))
#define ME_TEXT(n) ((volatile unsigned char*)(n)+ME_LINE_TEXT)
#define ME_INDEX(p,n,i) (((volatile int*)ME_U(p,n))[(i)])
enum {ME_READONLY=0x800,ME_BASELINES=0x1000,ME_WRAP=0x2000,
      ME_PASSWORD_STYLE=0x20,ME_DISABLED=0x4000000};
static inline volatile NativeMultiEditState *me_state(int w)
{return (volatile NativeMultiEditState*)native_gui_GetWindowAdditionalData2(w);}
static inline int me_div(int a,int b)
{return (int)native_runtime_map_divide((unsigned)a,(unsigned)b);}
static inline int me_mul(int a,int b){return (int)((unsigned)a*(unsigned)b);}
static inline void me_notify(int window,unsigned code)
{unsigned parent=native_gui_GetParent((unsigned)window);unsigned id=native_gui_GetDlgCtrlID((unsigned)window);native_gui_SendNotifyMessage(parent,0x120,(unsigned short)id|(code<<16),(unsigned)window);}
#include "native_gui_multiedit_navigation.h"
void native_gui_multiedit_SetText(int,volatile NativeMultiEditState*,const unsigned char*,unsigned);
void native_gui_multiedit_UpdateScrollbars(int,volatile NativeMultiEditState*,unsigned);
void native_gui_multiedit_RepaintBackground(int,unsigned,unsigned,const Rect*);
void native_gui_multiedit_ReverseSelection(int,volatile NativeMultiEditState*,Rect);
#include "native_gui_packed_operations.h"
int native_gui_multiedit_OnKeyDown(int,unsigned,unsigned,unsigned);
int native_gui_multiedit_OnCharacter(int,unsigned,unsigned,unsigned);
int native_gui_multiedit_OnVScroll(int,unsigned,unsigned,unsigned);
int native_gui_multiedit_OnHScroll(int,unsigned,unsigned,unsigned);
int native_gui_multiedit_SetSelection(int,unsigned,unsigned,unsigned);
#endif
