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
void native_gui_ClipRectIntersect(volatile DC*,const volatile Rect*);
#define ME_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define ME_I(p,n) (*(volatile int*)((volatile u8*)(p)+(n)))
#define ME_U(p,n) (*(volatile unsigned*)((volatile u8*)(p)+(n)))
#define ME_NODE(p,n) ((volatile NativeMultiEditLine*)ME_U(p,n))
#define ME_TEXT(n) ((volatile unsigned char*)(n)+16)
#define ME_INDEX(p,n,i) (((volatile int*)ME_U(p,n))[(i)])
enum {
    ME_FLAGS=0,ME_ROW=4,ME_XSCROLL=8,ME_TOP=12,ME_BOTTOM=16,
    ME_VISIBLE=20,ME_LINES=24,ME_PAGE=28,ME_SEL_LEFT=32,ME_SEL_TOP=36,
    ME_SEL_RIGHT=40,ME_SEL_BOTTOM=44,ME_PASSWORD=48,
    ME_LEFT=52,ME_TOP_MARGIN=56,ME_RIGHT=60,ME_BOTTOM_MARGIN=64,
    ME_LINE_HEIGHT=68,ME_LIMIT=72,ME_TEXT_LENGTH=76,ME_LINE_LIMIT=80,
    ME_CARET_X=84,ME_CARET_Y=88,ME_UNKNOWN92=92,ME_UNKNOWN96=96,
    ME_BUFFER_CAPACITY=100,ME_BUFFER=104,ME_HEAD=1128,ME_TAIL=1132,
    ME_CHAR_COUNT=1136,ME_BYTE_POSITIONS=1140,ME_ADVANCES=1144,
    ME_EXTENT_WIDTH=1148,ME_EXTENT_HEIGHT=1152,ME_COLUMN=1156,
    ME_LEFT_COLUMN=1160,ME_ANCHOR_ROW=1164,ME_ANCHOR_COLUMN=1168,
    ME_SAVED_TOP=1172,ME_SAVED_BOTTOM=1176,ME_ANCHOR_ACTIVE=1180,
    ME_UNKNOWN1184=1184,ME_WRAPPED_LINES=1188,ME_FONT=1192,
    ME_DRAW_LEFT=1196,ME_DRAW_TOP=1200,ME_DRAW_RIGHT=1204,
    ME_DRAW_BOTTOM=1208,ME_FULL_PAINT=1212
};
enum {ME_READONLY=0x800,ME_BASELINES=0x1000,ME_WRAP=0x2000,
      ME_PASSWORD_STYLE=0x20,ME_DISABLED=0x4000000};
static inline volatile NativeMultiEditState *me_state(int w)
{return (volatile NativeMultiEditState*)native_gui_GetWindowAdditionalData2(w);}
static inline int me_div(int a,int b)
{return (int)native_runtime_map_divide((unsigned)a,(unsigned)b);}
static inline int me_mul(int a,int b){return (int)((unsigned)a*(unsigned)b);}
static inline void me_notify(int window,unsigned code)
{unsigned parent=native_gui_GetParent((unsigned)window);unsigned id=native_gui_GetDlgCtrlID((unsigned)window);native_gui_SendNotifyMessage(parent,0x120,(unsigned short)id|(code<<16),(unsigned)window);}
int native_gui_multiedit_LeftColumnForEnd(int,volatile NativeMultiEditLine*);
void native_gui_multiedit_SetText(int,volatile NativeMultiEditState*,const unsigned char*,unsigned);
int native_gui_multiedit_ColumnAtX(int,volatile NativeMultiEditLine*,int);
void native_gui_multiedit_UpdateScrollbars(int,volatile NativeMultiEditState*,unsigned);
/* Shared five helpers are owned by the GAL recovery stage. */
int native_gui_multiedit_SetColumnsFromX(int,int,int,int);
void native_gui_multiedit_UpdateCaret(int);
void native_gui_multiedit_SetActiveCaret(int,unsigned);
int native_gui_multiedit_CountCharactersBeforeByte(const unsigned char*,int);
int native_gui_multiedit_PositionToWrappedCell(int,volatile NativeMultiEditState*,int,int*);
void native_gui_multiedit_RepaintBackground(int,unsigned,unsigned,const Rect*);
void native_gui_multiedit_ReverseSelection(int,volatile NativeMultiEditState*,Rect);
void native_gui_ReverseScr(int,int,int,int,int);
void native_gui_DrawHVDotLine(int,int,int,int,unsigned);
int native_gui_multiedit_OnKeyDown(int,unsigned,unsigned,unsigned);
int native_gui_multiedit_OnCharacter(int,unsigned,unsigned,unsigned);
int native_gui_multiedit_OnVScroll(int,unsigned,unsigned,unsigned);
int native_gui_multiedit_OnHScroll(int,unsigned,unsigned,unsigned);
int native_gui_multiedit_SetSelection(int,unsigned,unsigned,unsigned);
#endif
