/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_TIME_SETTINGS_ABI_H
#define NATIVE_TIME_SETTINGS_ABI_H
#include "time_settings_rtc_types.h"
#include "native_launcher.h"
#include "native_runtime.h"
#include "native_recovered_calls.h"
#include "native_gui_pixel.h"
#define TS_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define TS_ADDR(p) ((unsigned)(p))
typedef struct {
    int year,month,day,hour,minute,second;
    unsigned char key_hover,key_pressed,field,digits;
    short commit,ampm,keypad,editing;
} time_settings_state;
typedef struct {
    int year,month,day,hour,minute;
    short flag6; unsigned short reserved22;
    unsigned format;
    short flag7; unsigned short ampm;
} time_settings_initial;
typedef struct {
    int year,month,day,hour,minute;
    unsigned char field,reserved21;
    short flag7,ampm,editing;
    unsigned char digits,key_hover;
    short keypad,flag6;
} time_settings_paint_state;
_Static_assert(sizeof(time_settings_state)==36 && offsetof(time_settings_state,key_hover)==24 && offsetof(time_settings_state,editing)==34,"time globals at 02306FFC");
_Static_assert(sizeof(time_settings_initial)==32 && offsetof(time_settings_initial,format)==24 && offsetof(time_settings_initial,ampm)==30,"initial snapshot holes preserved");
_Static_assert(sizeof(time_settings_paint_state)==36 && offsetof(time_settings_paint_state,flag6)==32 && offsetof(time_settings_paint_state,key_hover)==29,"34 meaningful paint snapshot bytes");
#define TS (*(volatile time_settings_state*)0x2306ffcu)
#define TS_FORMAT (*(volatile unsigned char*)0x3fddu)
#define TS_LIST (*(volatile unsigned*)0x2306ff8u)
static inline int ts_add(int a,int b){return (int)((unsigned)a+(unsigned)b);}
static inline int ts_sub(int a,int b){return (int)((unsigned)a-(unsigned)b);}
static inline int ts_div(int a,int b){return (int)native_runtime_map_divide((unsigned)a,(unsigned)b);}
static inline int ts_rem(int a,int b){return (int)native_runtime_signed_remainder((unsigned)a,(unsigned)b);}

/* Explicit original services outside this application. RTC Set really takes
 * two by-value aggregates: eight TimeInfo bytes followed by six DateInfo. */
void time_backend_GetCurrDateTime(time_settings_rtc_time*,time_settings_rtc_date*);
void time_backend_SetCurrDateTime(time_settings_rtc_time,time_settings_rtc_date);
int time_backend_GetNewestAlarmInfo(void);
int time_backend_format(char *destination,const char *format,...);
#include "native_gui_messagebox_api.h"
static inline int time_backend_MessageBox(int w,const signed char*t,const signed char*c,unsigned s)
{return native_gui_MessageBox((int)w,(const signed char*)t,(const signed char*)c,s);}
void time_backend_FillBox(int,int,int,int,int);
#include "native_gui_image_area.h"
static inline void time_backend_DrawBitmap(int a0,int a1,int a2,int a3,int a4,unsigned char* a5)
{native_gui_PutImageArea((int)a0,(int)a1,(int)a2,(int)a3,(int)a4,(unsigned char*)a5);}
void time_backend_DrawSubBitmap(int,int,int,int,int,unsigned char*,int,int);
int time_backend_TextOut(int,int,int,const signed char*,int);
unsigned time_backend_MoveWindow(int,int,int,int,int,unsigned);
void time_backend_Help(int,unsigned char*);
#define TS_TEXT(d,x,y,s) time_backend_TextOut((int)((int)(d)),(x),(y),(const signed char*)((const signed char*)(s)),-1)
#define TS_IMAGE(d,x,y,w,h,p) time_backend_DrawBitmap((int)(d),(x),(y),(w),(h),(unsigned char*)(unsigned)(p))
#define TS_PART(d,x,y,w,h,p,dx,dy) time_backend_DrawSubBitmap((int)(d),(x),(y),(w),(h),(unsigned char*)(unsigned)(p),(dx),(dy))
unsigned native_gui_TranslateMessage(native_message*);
unsigned native_gui_DestroyControl(unsigned);
unsigned native_gui_GetWindowAdditionalData(unsigned);
unsigned native_runtime_memset(unsigned,unsigned,unsigned);

int native_time_IsLeapYear(int);
int native_time_DaysInMonth(int,int);
void native_time_ResetInputState(void);
int native_time_InvalidateBox(unsigned,int,int,int,int);
void native_time_ReadClock(volatile int*,volatile int*,volatile int*,volatile int*,volatile int*,volatile int*);
void native_time_WriteClock(unsigned,unsigned,unsigned,unsigned,unsigned,unsigned);
void native_time_SaveInitial(volatile time_settings_initial*);
void native_time_RestoreFormat(const volatile time_settings_initial*);
void native_time_To24Hour(volatile int*,short);
void native_time_To12Hour(volatile int*,volatile short*);
int native_time_AdjustTimezone(int,int,short,volatile short*,volatile int*,volatile int*,volatile int*,volatile int*,volatile int*);
unsigned char native_time_HitDigitKey(int,int,volatile unsigned char*);
int native_time_DigitKeyPosition(volatile int*,volatile int*,unsigned);
int native_time_HitTimeFields(int,int,int,int,int);
int native_time_InputInvalid(void);
int native_time_ClampInput(void);
volatile int *native_time_SelectedField(void);
void native_time_FinishField(void);
void native_time_ActivateEditing(unsigned);
void native_time_Backspace(void);
void native_time_ProcessKey(unsigned,unsigned);
int native_time_ConfirmClose(unsigned);
void native_time_SelectFieldAt(int,int,int,int,int);
void native_time_SelectAmPmAt(unsigned,int,int);
void native_time_MoveDigitHover(unsigned,int,int);
void native_time_ReleaseDigitKey(unsigned,int,int);
void native_time_DrawTextCells(unsigned,const signed char*,int,int);
void native_time_PaintTimeFields(unsigned,int,int,int);
void native_time_PaintKeypad(unsigned,unsigned);
void native_time_PaintChoices(unsigned,int,int,int,int,short,const char*,const char*);
int native_time_HitChoice(int,int);
void native_time_ReleaseChoice(unsigned,int,int);
void native_time_SavePaintState(volatile time_settings_paint_state*);
void native_time_InvalidateChanges(unsigned,const volatile time_settings_paint_state*);
int native_time_FormatWindowProc(int,int,unsigned,unsigned);
int native_time_WindowProc(int,int,unsigned,unsigned);
void native_time_BuildWindow(volatile native_gui_main_create*,native_proc4,unsigned,unsigned,unsigned);
int native_time_RunFormatPicker(void);
int native_time_settings(int);
int native_time_settings_API(void);
unsigned native_time_AsciiParity(unsigned);
#endif
