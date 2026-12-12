/* SPDX-License-Identifier: Apache-2.0 */
#include "time_settings_abi.h"
TS_FN(native_time_ResetInputState)
void native_time_ResetInputState(void)
{
    TS.field=0;TS.editing=0;TS.digits=0;TS.keypad=0;
    TS.key_pressed=255;TS.key_hover=255;TS.commit=0;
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
    time_backend_GetCurrDateTime(&t,&d);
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
    time_backend_SetCurrDateTime(t,d);
}
TS_FN(native_time_SaveInitial)
void native_time_SaveInitial(volatile time_settings_initial *s)
{
    s->year=TS.year;s->month=TS.month;s->day=TS.day;s->hour=TS.hour;s->minute=TS.minute;
    s->flag6=(TS_FORMAT>>6)&1;s->format=TS_FORMAT&63;
    s->flag7=TS_FORMAT>>7;s->ampm=(unsigned short)TS.ampm;
}
TS_FN(native_time_RestoreFormat)
void native_time_RestoreFormat(const volatile time_settings_initial *s)
{
    /* Native uses addition, with an intervening byte store at each step. */
    unsigned value=(TS_FORMAT&127u)+((unsigned)(int)s->flag7<<7);
    TS_FORMAT=(unsigned char)value;
    value=(value&191u)+((unsigned)(int)s->flag6<<6);
    TS_FORMAT=(unsigned char)value;
    value=(value&192u)+((unsigned char)s->format);
    TS_FORMAT=(unsigned char)value;
    TS.ampm=(short)s->ampm;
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
    if((unsigned)*year-1901u<=148u)return 1;
    *year=y;*month=m;*day=d;*hour=h;*minute=n;
    return 0;
}
TS_FN(native_time_InputInvalid)
int native_time_InputInvalid(void)
{
    int year=TS.year;
    if((unsigned)year-1000u<=900u || year>2049 || TS.month>12 ||
        TS.day>native_time_DaysInMonth(year,TS.month) ||
        TS.hour>((TS_FORMAT>>7)?23:12) || TS.minute>59 || TS.second>59)return 1;
    unsigned digits=TS.digits;
    return TS.field==0?digits==4:digits==2;
}
TS_FN(native_time_ClampInput)
int native_time_ClampInput(void)
{
    int editing=TS.editing;
    if(TS.year>2049){TS.year=editing?2049:1901;return 1;}
    if(TS.year<=1900){TS.year=editing?1901:2049;return 1;}
    if(TS.month<=0){TS.month=editing?1:12;return 1;}
    if(TS.month>12){TS.month=editing?12:1;return 1;}
    if(TS.day>native_time_DaysInMonth(TS.year,TS.month)){
        TS.day=editing?native_time_DaysInMonth(TS.year,TS.month):1;return 1;
    }
    if(TS.day<=0){TS.day=editing?1:native_time_DaysInMonth(TS.year,TS.month);return 1;}
    int limit=(TS_FORMAT>>7)?23:12;
    if(TS.hour>limit){TS.hour=editing?limit:((TS_FORMAT>>7)?0:1);return 1;}
    int minimum=(TS_FORMAT>>7)?0:1;
    if(TS.hour<minimum){TS.hour=editing?minimum:((TS_FORMAT>>7)?23:12);return 1;}
    if(TS.minute>59){TS.minute=editing?59:0;return 1;}
    if(TS.minute<0){TS.minute=editing?0:59;return 1;}
    if(TS.second>59){TS.second=editing?59:0;return 1;}
    if(TS.second<0){TS.second=editing?0:59;return 1;}
    return 0;
}
TS_FN(native_time_SelectedField)
volatile int *native_time_SelectedField(void)
{
    unsigned field=TS.field;
    if(field==0)return &TS.year;if(field==1)return &TS.month;if(field==2)return &TS.day;
    if(field==3)return &TS.hour;if(field==4)return &TS.minute;return &TS.second;
}
TS_FN(native_time_FinishField)
void native_time_FinishField(void){native_time_ClampInput();TS.digits=0;TS.editing=0;}
TS_FN(native_time_SavePaintState)
void native_time_SavePaintState(volatile time_settings_paint_state *s)
{
    s->year=TS.year;s->month=TS.month;s->day=TS.day;s->hour=TS.hour;s->minute=TS.minute;
    s->flag7=TS_FORMAT>>7;s->ampm=TS.ampm;s->field=TS.field;s->editing=TS.editing;
    s->digits=TS.digits;s->key_hover=TS.key_hover;s->keypad=TS.keypad;s->flag6=(TS_FORMAT>>6)&1;
}
TS_FN(native_time_AsciiParity)
unsigned native_time_AsciiParity(unsigned text)
{
    const signed char *p=(const signed char*)text;unsigned pairs=0,trailing=0;
    while(*p){if(*p<0){if(!p[1]){trailing=1;break;}++pairs;p+=2;}else ++p;}
    return (native_runtime_strlen(text)-(pairs*2u+trailing))&1u;
}
