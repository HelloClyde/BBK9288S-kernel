/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_TIME_SETTINGS_ABI_H
#define NATIVE_TIME_SETTINGS_ABI_H
#include "native_sprintf.h"
#include "native_retained_ram.h"
#include "time_settings_rtc_types.h"
#include "native_launcher.h"
#include "native_runtime.h"
#include "native_recovered_calls.h"
#include "native_gui_pixel.h"
#include "native_gui_listbox_options.h"

/* The five controls wrap at minutes. The sixth column in the ROM record
 * is still copied, and the original field resolver falls back to seconds. */
enum TimeEditField {
    TS_YEAR, TS_MONTH, TS_DAY, TS_HOUR, TS_MINUTE, TS_SECOND,
    TS_COLUMN_COUNT
};
enum TimeEditLimit {
    TS_FIRST_YEAR = 1901, TS_LAST_YEAR = 2049,
    TS_YEAR_DIGITS = 4, TS_PAIR_DIGITS = 2
};

/* The retained format byte has a city number and two independent flags.
 * Keep byte stores and carry propagation on RestoreFormat and city close. */
enum TimeFormat {
    TS_LOCAL_SHIFT = 6,
    TS_24H_SHIFT = 7,
    TS_CITY_MASK = (1 << TS_LOCAL_SHIFT) - 1,
    TS_LOCAL = 1 << TS_LOCAL_SHIFT,
    TS_24H = 1 << TS_24H_SHIFT,
    TS_KEEP_FLAGS = TS_LOCAL | TS_24H,
    TS_CLEAR_LOCAL = TS_24H | TS_CITY_MASK,
    TS_CLEAR_24H = TS_LOCAL | TS_CITY_MASK
};

/* Label origin is in client coordinates. Field selection first translates
 * that origin to the coordinate used by the stock digit editor. */
enum TimeFieldLayout {
    TS_CELL_WIDTH = 8,
    TS_FIELD_HEIGHT = 16,
    TS_FIELD_WIDTH = TS_PAIR_DIGITS * TS_CELL_WIDTH,
    TS_YEAR_WIDTH = TS_YEAR_DIGITS * TS_CELL_WIDTH,
    TS_LABEL_X = 10, TS_LABEL_WIDTH = 40,
    TS_FIELDS_X = TS_LABEL_X + TS_LABEL_WIDTH,
    TS_FIELDS_Y = 12, TS_ROW_STEP = 22,
    TS_MONTH_OFFSET = TS_YEAR_WIDTH + TS_CELL_WIDTH,
    TS_MINUTE_OFFSET = TS_FIELD_WIDTH + TS_CELL_WIDTH,
    TS_DAY_OFFSET = TS_MONTH_OFFSET + TS_MINUTE_OFFSET,
    TS_FIELDS_WIDTH = TS_DAY_OFFSET + TS_FIELD_WIDTH,
    TS_FIELDS_HEIGHT = TS_ROW_STEP + TS_FIELD_HEIGHT,
    TS_EDITOR_X = 55,
    TS_AM_X = 60, TS_PM_X = TS_AM_X + TS_MINUTE_OFFSET,
    TS_AMPM_Y = 98, TS_AMPM_WIDTH = TS_MINUTE_OFFSET + TS_FIELD_WIDTH
};

enum TimeKeypadLayout {
    TS_KEYPAD_COLUMNS = 8, TS_KEYPAD_ROWS = 2,
    TS_KEYPAD_ZERO = 9,
    TS_KEYPAD_Y = 184,
    TS_KEY_STEP_X = 20, TS_KEY_STEP_Y = 18,
    TS_KEYPAD_WIDTH = TS_KEYPAD_COLUMNS * TS_KEY_STEP_X,
    TS_WINDOW_WIDTH = TS_KEYPAD_WIDTH,
    TS_KEYPAD_HEIGHT = TS_KEYPAD_ROWS * TS_KEY_STEP_Y,
    TS_KEY_WIDTH = TS_KEY_STEP_X - 1,
    TS_KEY_HEIGHT = TS_KEY_STEP_Y - 1,
    TS_KEY_TOP = TS_KEYPAD_Y + 1,
    TS_KEY_HIT_TOP = TS_KEY_TOP + 1,
    TS_KEY_HIT_BOTTOM_ROW = TS_KEY_HIT_TOP + TS_KEY_STEP_Y,
    TS_KEY_HIT_HEIGHT = TS_KEY_HEIGHT - 2,
    TS_KEY_HIT_RIGHT = TS_KEY_WIDTH - 1,
    TS_WINDOW_HEIGHT = TS_KEYPAD_Y + TS_KEYPAD_HEIGHT,
    TS_FULL_HEIGHT = 240,
    TS_TITLE_HEIGHT = TS_FULL_HEIGHT - TS_WINDOW_HEIGHT
};

/* key_hover shares one byte between the 2 x 8 keypad and four choices.
 * The index in the keypad is independent of the action code it emits. */
enum TimeTouchTarget {
    TS_KEYPAD_LAST = TS_KEYPAD_COLUMNS * TS_KEYPAD_ROWS - 1,
    TS_SELECT_24H = 101,
    TS_SELECT_12H = 102,
    TS_SELECT_LOCAL = 201,
    TS_SELECT_WORLD = 202,
    TS_NO_TARGET = 255
};
enum TimeKeypadCode {
    TS_PAD_UP = 11,
    TS_PAD_DOWN = 12,
    TS_PAD_LEFT = 13,
    TS_PAD_RIGHT = 14,
    TS_PAD_BACKSPACE = 15,
    TS_PAD_ENTER = 16
};
enum { TS_ID_CITIES = 10005 };
#define TS_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define TS_ADDR(p) ((unsigned)(p))
typedef struct {
    int year,month,day,hour,minute,second;
    unsigned char key_hover,key_pressed,field,digits;
    short commit,ampm,keypad,editing;
} time_settings_state;
typedef struct {
    int year,month,day,hour,minute;
    short local; unsigned short reserved22;
    unsigned city;
    short use24; unsigned short ampm;
} time_settings_initial;
typedef struct {
    int year,month,day,hour,minute;
    unsigned char field,reserved21;
    short use24,ampm,editing;
    unsigned char digits,key_hover;
    short keypad,local;
} time_settings_paint_state;
_Static_assert(sizeof(time_settings_state)==36 && offsetof(time_settings_state,key_hover)==24 && offsetof(time_settings_state,editing)==34,"time globals at 02306FFC");
_Static_assert(sizeof(time_settings_initial)==32 && offsetof(time_settings_initial,city)==24 && offsetof(time_settings_initial,ampm)==30,"initial snapshot holes preserved");
_Static_assert(sizeof(time_settings_paint_state)==36 && offsetof(time_settings_paint_state,local)==32 && offsetof(time_settings_paint_state,key_hover)==29,"34 meaningful paint snapshot bytes");
_Static_assert(offsetof(time_settings_initial,local)==20 && offsetof(time_settings_initial,use24)==28,
               "saved local and 24-hour flags");
_Static_assert(offsetof(time_settings_paint_state,use24)==22 && offsetof(time_settings_state,field)==26,
               "paint and edit field offsets");
extern volatile unsigned native_time_FormatList;
extern volatile time_settings_state native_time_Edit;

/* Type-only RAM view. Reserved gaps have no storage. An operand expressed
 * against the fixed view preserves the original C33 instruction layout. */
typedef struct {
    __typeof__(native_time_FormatList) FormatList;
    __typeof__(native_time_Edit) Edit;
} ts_ram_view;
#define TS_RAM (*(volatile ts_ram_view *)0x02306ff8u)
_Static_assert(offsetof(ts_ram_view,FormatList)==0,"FormatList offset");
_Static_assert(offsetof(ts_ram_view,Edit)==4,"Edit offset");

#define TS_FORMAT BBK_RETAINED.clock_format

static inline int ts_add(int a,int b){return (int)((unsigned)a+(unsigned)b);}
static inline int ts_sub(int a,int b){return (int)((unsigned)a-(unsigned)b);}
static inline int ts_div(int a,int b){return (int)native_runtime_map_divide((unsigned)a,(unsigned)b);}
static inline int ts_rem(int a,int b){return (int)native_runtime_signed_remainder((unsigned)a,(unsigned)b);}

/* Dirty rectangles and the pressed bitmap share row/column spacing.
 * Do not truncate the row to one bit for out-of-range input codes. */
static inline int ts_key_x(unsigned key)
{
    return (int)((key % TS_KEYPAD_COLUMNS) * TS_KEY_STEP_X);
}
static inline int ts_key_row_y(unsigned key)
{
    return (int)((key / TS_KEYPAD_COLUMNS) * TS_KEY_STEP_Y);
}

/* Explicit original services outside this application. RTC Set really takes
 * two by-value aggregates: eight TimeInfo bytes followed by six DateInfo. */
void native_rtc_GetCurrDateTime(time_settings_rtc_time*,time_settings_rtc_date*);
void native_rtc_SetCurrDateTime(time_settings_rtc_time,time_settings_rtc_date);
int native_alarm_GetNewestAlarmInfo(void);
#include "native_gui_messagebox_api.h"
#include "native_gui_fillbox.h"
#include "native_gui_image_area.h"
#include "native_gui_text_calls.h"
#include "native_gui_bitblt.h"
#include "native_gui_help.h"
#define TS_TEXT(d,x,y,s) native_gui_TextOutLen((int)(d),(x),(y),(const signed char*)(s),-1)
#define TS_IMAGE(d,x,y,w,h,p) native_gui_PutImageArea((int)(d),(x),(y),(w),(h),(unsigned char*)(unsigned)(p))
#define TS_PART(d,x,y,w,h,p,dx,dy) native_gui_PutSubImageArea((int)(d),(x),(y),(w),(h),(unsigned char*)(unsigned)(p),(dx),(dy))
#include "native_gui_message_calls.h"
#include "native_gui_window_calls.h"
#include "native_runtime_bytes.h"

int native_time_IsLeapYear(int);
int native_time_DaysInMonth(int,int);
void native_time_ResetInputState(void);
int native_time_InvalidateBox(unsigned,int,int,int,int);
static inline void ts_invalidate_key(unsigned window, unsigned key)
{
    native_time_InvalidateBox(window, ts_key_x(key), ts_add(TS_KEY_TOP, ts_key_row_y(key)),
                              TS_KEY_WIDTH, TS_KEY_HEIGHT);
}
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
