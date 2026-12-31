/* SPDX-License-Identifier: Apache-2.0 */
#include "time_settings_abi.h"
TS_FN(native_time_ResetInputState)
void native_time_ResetInputState(void)
{
    TS_RAM.Edit.field = TS_YEAR;TS_RAM.Edit.editing=0;TS_RAM.Edit.digits=0;TS_RAM.Edit.keypad=0;
    TS_RAM.Edit.key_pressed=TS_NO_TARGET;TS_RAM.Edit.key_hover=TS_NO_TARGET;TS_RAM.Edit.commit=0;
}
TS_FN(native_time_InvalidateBox)
int native_time_InvalidateBox(unsigned window,int x,int y,int width,int height)
{
    struct native_gui_rectangle r={x,y,ts_sub(ts_add(x,width),1),ts_sub(ts_add(y,height),1)};
    return native_gui_InvalidateRect(window,&r,1);
}
TS_FN(native_time_ReadClock)
void native_time_ReadClock(volatile int *second,volatile int *minute,volatile int *hour,volatile int *day,volatile int *month,volatile int *year)
{
    time_settings_rtc_time t;time_settings_rtc_date d;
    native_rtc_GetCurrDateTime(&t,&d);
    *second=t.second;*minute=t.minute;*hour=t.hour;
    *day=d.day;*month=d.month;*year=d.year;
}
TS_FN(native_time_WriteClock)
void native_time_WriteClock(unsigned second,unsigned minute,unsigned hour,unsigned day,unsigned month,unsigned year)
{
    /* The pinned compiler rounds an SP-relative word load down when the
     * six-byte DateInfo local begins at SP+26. Explicit object alignment
     * preserves the SDK two-aggregate contract and the exact native 14 bytes. */
    _Alignas(4) time_settings_rtc_date d={(unsigned short)year,(unsigned char)month,(unsigned char)day,0,0};
    _Alignas(4) time_settings_rtc_time t={(unsigned char)hour,(unsigned char)minute,(unsigned char)second,0,0,0};
    native_rtc_SetCurrDateTime(t,d);
}
TS_FN(native_time_SaveInitial)
void native_time_SaveInitial(volatile time_settings_initial *s)
{
    s->year=native_time_Edit.year;s->month=native_time_Edit.month;s->day=native_time_Edit.day;s->hour=native_time_Edit.hour;s->minute=native_time_Edit.minute;
    s->local=(TS_FORMAT >> TS_LOCAL_SHIFT)&1;s->city=TS_FORMAT & TS_CITY_MASK;
    s->use24=TS_FORMAT >> TS_24H_SHIFT;s->ampm=(unsigned short)native_time_Edit.ampm;
}
TS_FN(native_time_RestoreFormat)
void native_time_RestoreFormat(const volatile time_settings_initial *s)
{
    /* Native uses addition, with an intervening byte store at each step. */
    unsigned value=(TS_FORMAT & TS_CLEAR_24H)+((unsigned)(int)s->use24 << TS_24H_SHIFT);
    TS_FORMAT=(unsigned char)value;
    value=(value & TS_CLEAR_LOCAL)+((unsigned)(int)s->local << TS_LOCAL_SHIFT);
    TS_FORMAT=(unsigned char)value;
    value=(value & TS_KEEP_FLAGS)+((unsigned char)s->city);
    TS_FORMAT=(unsigned char)value;
    native_time_Edit.ampm=(short)s->ampm;
}
TS_FN(native_time_To24Hour)
void native_time_To24Hour(volatile int *hour,short ampm)
{
    if(ampm){if(*hour==12)*hour=0;}
    else if(*hour!=12)*hour=ts_add(*hour,12);
}
TS_FN(native_time_To12Hour)
void native_time_To12Hour(volatile int *hour,volatile short *ampm)
{
    short value;
    if(*hour>12){*hour=ts_sub(*hour,12);value=0;}
    else if(*hour==0){*hour=12;value=1;}
    else value=*hour==12?0:1;
    *ampm=value;
}
TS_FN(native_time_AdjustTimezone)
int native_time_AdjustTimezone(int old_minutes,int new_minutes,short use24,volatile short *ampm,
    volatile int *year,volatile int *month,volatile int *day,volatile int *hour,volatile int *minute)
{
    int y=*year,m=*month,d=*day,h=*hour,n=*minute;
    if(!use24)native_time_To24Hour(hour,*ampm);
    int total=ts_add((int)((unsigned)*hour*60u),(int)(unsigned)*minute);
    total=ts_add(total,ts_sub(new_minutes,old_minutes));
    if(total<0){
        total=ts_add(total,1440);*day=ts_sub(*day,1);
        if(*day<=0){
            *month=ts_sub(*month,1);
            if(*month<=0){*month=12;*year=ts_sub(*year,1);}
            *day=native_time_DaysInMonth(*year,*month);
        }
    }else if(total>1439){
        total=ts_sub(total,1440);*day=ts_add(*day,1);
        if(*day>native_time_DaysInMonth(*year,*month)){
            *day=1;*month=ts_add(*month,1);
            if(*month>12){*month=1;*year=ts_add(*year,1);}
        }
    }
    *hour=ts_div(total,60);*minute=ts_rem(total,60);
    if(!use24)native_time_To12Hour(hour,ampm);
    if((unsigned)*year - TS_FIRST_YEAR <= TS_LAST_YEAR - TS_FIRST_YEAR)return 1;
    *year=y;*month=m;*day=d;*hour=h;*minute=n;
    return 0;
}
TS_FN(native_time_InputInvalid)
int native_time_InputInvalid(void)
{
    int year=TS_RAM.Edit.year;
    /* Years with fewer than four digits are still being entered. */
    if((unsigned)year - 1000u <= (TS_FIRST_YEAR - 1) - 1000u || year > TS_LAST_YEAR || TS_RAM.Edit.month>12 ||
        TS_RAM.Edit.day>native_time_DaysInMonth(year,TS_RAM.Edit.month) ||
        TS_RAM.Edit.hour>((TS_FORMAT >> TS_24H_SHIFT)?23:12) || TS_RAM.Edit.minute>59 || TS_RAM.Edit.second>59)return 1;
    unsigned digits=TS_RAM.Edit.digits;
    return TS_RAM.Edit.field == TS_YEAR ? digits == TS_YEAR_DIGITS : digits == TS_PAIR_DIGITS;
}
TS_FN(native_time_ClampInput)
int native_time_ClampInput(void)
{
    int editing=TS_RAM.Edit.editing;
    if(TS_RAM.Edit.year > TS_LAST_YEAR){TS_RAM.Edit.year=editing ? TS_LAST_YEAR : TS_FIRST_YEAR;return 1;}
    if(TS_RAM.Edit.year < TS_FIRST_YEAR){TS_RAM.Edit.year=editing ? TS_FIRST_YEAR : TS_LAST_YEAR;return 1;}
    if(TS_RAM.Edit.month<=0){TS_RAM.Edit.month=editing?1:12;return 1;}
    if(TS_RAM.Edit.month>12){TS_RAM.Edit.month=editing?12:1;return 1;}
    if(TS_RAM.Edit.day>native_time_DaysInMonth(TS_RAM.Edit.year,TS_RAM.Edit.month)){
        TS_RAM.Edit.day=editing?native_time_DaysInMonth(TS_RAM.Edit.year,TS_RAM.Edit.month):1;return 1;
    }
    if(TS_RAM.Edit.day<=0){TS_RAM.Edit.day=editing?1:native_time_DaysInMonth(TS_RAM.Edit.year,TS_RAM.Edit.month);return 1;}
    int limit=(TS_FORMAT >> TS_24H_SHIFT)?23:12;
    if(TS_RAM.Edit.hour>limit){TS_RAM.Edit.hour=editing?limit:((TS_FORMAT >> TS_24H_SHIFT)?0:1);return 1;}
    int minimum=(TS_FORMAT >> TS_24H_SHIFT)?0:1;
    if(TS_RAM.Edit.hour<minimum){TS_RAM.Edit.hour=editing?minimum:((TS_FORMAT >> TS_24H_SHIFT)?23:12);return 1;}
    if(TS_RAM.Edit.minute>59){TS_RAM.Edit.minute=editing?59:0;return 1;}
    if(TS_RAM.Edit.minute<0){TS_RAM.Edit.minute=editing?0:59;return 1;}
    if(TS_RAM.Edit.second>59){TS_RAM.Edit.second=editing?59:0;return 1;}
    if(TS_RAM.Edit.second<0){TS_RAM.Edit.second=editing?0:59;return 1;}
    return 0;
}
TS_FN(native_time_SelectedField)
volatile int *native_time_SelectedField(void)
{
    unsigned field=TS_RAM.Edit.field;
    if (field == TS_YEAR) return &TS_RAM.Edit.year;
    if (field == TS_MONTH) return &TS_RAM.Edit.month;
    if (field == TS_DAY) return &TS_RAM.Edit.day;
    if (field == TS_HOUR) return &TS_RAM.Edit.hour;
    if (field == TS_MINUTE) return &TS_RAM.Edit.minute;
    return &TS_RAM.Edit.second;
}
TS_FN(native_time_FinishField)
void native_time_FinishField(void){native_time_ClampInput();TS_RAM.Edit.digits=0;TS_RAM.Edit.editing=0;}
TS_FN(native_time_SavePaintState)
void native_time_SavePaintState(volatile time_settings_paint_state *s)
{
    s->year=native_time_Edit.year;s->month=native_time_Edit.month;s->day=native_time_Edit.day;s->hour=native_time_Edit.hour;s->minute=native_time_Edit.minute;
    s->use24=TS_FORMAT >> TS_24H_SHIFT;s->ampm=native_time_Edit.ampm;s->field=native_time_Edit.field;s->editing=native_time_Edit.editing;
    s->digits=native_time_Edit.digits;s->key_hover=native_time_Edit.key_hover;s->keypad=native_time_Edit.keypad;s->local=(TS_FORMAT >> TS_LOCAL_SHIFT)&1;
}
TS_FN(native_time_AsciiParity)
unsigned native_time_AsciiParity(unsigned text)
{
    const signed char *p=(const signed char*)text;unsigned pairs=0,trailing=0;
    while(*p){if(*p<0){if(!p[1]){trailing=1;break;}++pairs;p+=2;}else ++p;}
    return (native_runtime_strlen(text)-(pairs*2u+trailing))&1u;
}

/* Original NOLOAD state. Keep the explicit initialization order. */
__attribute__((used,aligned(4),section(".bss.native_time_FormatList")))
__typeof__(native_time_FormatList) native_time_FormatList;
_Static_assert(sizeof(native_time_FormatList)==4,"time_FormatList extent");
__attribute__((used,aligned(4),section(".bss.native_time_Edit")))
__typeof__(native_time_Edit) native_time_Edit;
_Static_assert(sizeof(native_time_Edit)==36,"time_Edit extent");
