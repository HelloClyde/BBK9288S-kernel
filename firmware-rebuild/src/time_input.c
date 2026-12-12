/* SPDX-License-Identifier: Apache-2.0 */
#include "time_settings_abi.h"
TS_FN(native_time_HitDigitKey)
unsigned char native_time_HitDigitKey(int x,int y,volatile unsigned char *code)
{
    int base;
    if((unsigned)y-186u<=14u)base=0;
    else if((unsigned)y-204u<=14u)base=8;
    else base=-640;
    int column=ts_div(x,20),left=(int)((unsigned)column*20u);
    int index=(x>left && x<ts_add(left,18))?ts_add(base,column):ts_sub(base,80);
    *code=(unsigned char)(index==9?0:ts_add(index,1));
    return index<0?255:(unsigned char)index;
}
TS_FN(native_time_DigitKeyPosition)
int native_time_DigitKeyPosition(volatile int *x,volatile int *y,unsigned index)
{
    if(index>15)return 0;
    *x=(int)((index&7u)*20u+1u);*y=index>7?224:206;return 1;
}
static int open_box(int x,int y,int left,int top,int width,int height)
{return x>left && x<ts_add(left,width) && y>top && y<ts_add(top,height);}
TS_FN(native_time_HitTimeFields)
int native_time_HitTimeFields(int x,int y,int left,int top,int row_step)
{
    if(open_box(x,y,left,top,32,16) || open_box(x,y,ts_add(left,40),top,16,16) ||
        open_box(x,y,ts_add(left,64),top,16,16))return 1;
    top=ts_add(top,row_step);
    return open_box(x,y,left,top,16,16) || open_box(x,y,ts_add(left,24),top,16,16);
}
TS_FN(native_time_ActivateEditing)
void native_time_ActivateEditing(unsigned window)
{
    native_launcher_visibility(1,0);native_gui_SetActiveWindow(window);
    native_time_FinishField();TS.keypad=0;
}
TS_FN(native_time_Backspace)
void native_time_Backspace(void)
{
    TS.keypad=1;
    if(TS.editing){
        unsigned digits=TS.digits;TS.digits=digits>1?(unsigned char)(digits-1):0;
        volatile int *value=native_time_SelectedField();*value=ts_div(*value,10);
    }else{*native_time_SelectedField()=0;TS.editing=1;}
}
TS_FN(native_time_ProcessKey)
void native_time_ProcessKey(unsigned window,unsigned key)
{
    if(key==14)native_time_Backspace();
    else if(key==28 || key==1){
        unsigned commit=~0u;
        if(key==28){commit=1;TS.commit=1;}
        native_gui_PostMessage(window,102,commit,0);
    }else if(key==105 || key==106){
        unsigned field=TS.field;
        TS.field=key==105?(field?field-1:4):(field==4?0:field+1);
        native_time_FinishField();
    }else if(key==103 || key==108){
        TS.keypad=1;TS.editing=0;TS.digits=0;
        volatile int *value=native_time_SelectedField();
        *value=key==103?ts_add(*value,1):ts_sub(*value,1);
    }
    if(key==105 || key==106 || key==103 || key==108)native_time_ClampInput();
}
TS_FN(native_time_ConfirmClose)
int native_time_ConfirmClose(unsigned window)
{
    native_time_ActivateEditing(window);
    const volatile time_settings_initial *s=(const volatile time_settings_initial*)native_gui_GetWindowAdditionalData(window);
    if(TS.year==s->year && TS.month==s->month && TS.day==s->day && TS.hour==s->hour && TS.minute==s->minute &&
        (TS_FORMAT>>7)==s->flag7 && TS.ampm==(short)s->ampm && ((TS_FORMAT>>6)&1)==s->flag6 && (TS_FORMAT&63)==s->format)return 1;
    int choice=time_backend_MessageBox((int)window,(const signed char*)0x2230e74,(const signed char*)0x2230e80,0x22);
    if((unsigned)choice-6u>1)return 0;
    if(choice==6)TS.commit=1;
    return 1;
}
TS_FN(native_time_SelectFieldAt)
void native_time_SelectFieldAt(int origin_x,int top,int x,int y,int row_step)
{
    int year_end=TS.editing?63+(int)((unsigned)TS.digits*8u):95;
    int month_end=TS.editing && TS.month<=9?111:119;
    int hour_end=TS.editing && TS.hour<=9?71:79;
    unsigned original=TS.field;
    if(origin_x!=55)x=ts_add(x,ts_sub(55,origin_x));
    unsigned selected=TS.field;
    if(selected!=0 && open_box(x,y,55,top,32,16))selected=0;
    else if((selected>1 && x>95 && x<=110) || (selected==0 && x>year_end && x<ts_add(year_end,16))){
        if(y>top && y<ts_add(top,16))selected=1;
    }
    /* A failed first-row hit continues through the remaining native tests. */
    if(selected==TS.field){
        unsigned current=TS.field;
        int day_hit=(current>2 && x>119 && x<=134) ||
            (current==0 && x>ts_add(year_end,24) && x<ts_add(year_end,40)) ||
            (current==1 && x>month_end && x<ts_add(month_end,16));
        if(day_hit && y>top && y<ts_add(top,16))selected=2;
        else if(current!=3 && open_box(x,y,55,ts_add(top,row_step),16,16))selected=3;
        else if((((current-3u)>1u && x>79 && x<=94) || (current==3 && x>hour_end && x<ts_add(hour_end,16))) &&
            y>ts_add(top,row_step) && y<ts_add(ts_add(top,row_step),16))selected=4;
    }
    TS.field=(unsigned char)selected;
    if(TS.field!=original)native_time_FinishField();
}
TS_FN(native_time_SelectAmPmAt)
void native_time_SelectAmPmAt(unsigned window,int x,int y)
{
    if(TS_FORMAT>>7)return;
    if(!((unsigned)x-61u<=14u || (unsigned)x-85u<=14u) || y<=98 || y>113)return;
    native_time_ActivateEditing(window);TS.ampm=(unsigned)x-61u<=14u?1:0;
}
TS_FN(native_time_MoveDigitHover)
void native_time_MoveDigitHover(unsigned window,int x,int y)
{
    unsigned old=TS.key_hover;unsigned char code;
    TS.key_hover=native_time_HitDigitKey(x,y,&code);
    if(TS.key_hover!=TS.key_pressed)TS.key_hover=255;
    if(TS.key_hover!=old){
        unsigned key=TS.key_pressed;
        native_time_InvalidateBox(window,(int)((key&7u)*20u),(int)((key>>3)*18u+185u),19,17);
    }
}
TS_FN(native_time_ReleaseDigitKey)
void native_time_ReleaseDigitKey(unsigned window,int x,int y)
{
    unsigned char code;TS.key_hover=native_time_HitDigitKey(x,y,&code);
    if(TS.key_hover==TS.key_pressed && TS.key_hover!=255){
        unsigned key=0;
        if(code==15)key=14;else if(code==16)key=28;else if(code==11)key=103;
        else if(code==12)key=108;else if(code==13)key=105;else if(code==14)key=106;
        if(key)native_gui_PostMessage(window,16,key,0);
        else{
            TS.digits=(unsigned char)(TS.digits+1);
            volatile int *value=native_time_SelectedField();
            if(!TS.editing){*value=code;TS.editing=1;}
            else{
                *value=(int)((unsigned)*value*10u+code);
                if(native_time_InputInvalid())native_gui_PostMessage(window,16,106,0);
            }
        }
    }
    TS.key_hover=255;TS.key_pressed=255;
}
TS_FN(native_time_HitChoice)
int native_time_HitChoice(int x,int y)
{
    unsigned key=255;
    if((unsigned)x-10u<=33u){
        if((unsigned)y-79u<=14u)key=101;
        else if((unsigned)y-98u<=14u)key=102;
    }
    if(key==255 && (unsigned)x-11u<=78u){
        if((unsigned)y-141u<=14u)key=201;
        else if((unsigned)y-160u<=14u)key=202;
    }
    TS.key_hover=(unsigned char)key;return key!=255;
}
TS_FN(native_time_ReleaseChoice)
void native_time_ReleaseChoice(unsigned window,int x,int y)
{
    unsigned old=TS.key_hover;native_time_HitChoice(x,y);
    if(old!=TS.key_hover)return;
    TS.key_hover=255;
    if(old==101){
        if(!(TS_FORMAT>>7)){native_time_ActivateEditing(window);native_time_To24Hour(&TS.hour,TS.ampm);TS_FORMAT|=128;}
    }else if(old==102){
        if((TS_FORMAT>>7)==1){native_time_ActivateEditing(window);native_time_To12Hour(&TS.hour,&TS.ampm);TS_FORMAT&=127;}
    }else if(old==201){
        native_time_ActivateEditing(window);
        unsigned format=TS_FORMAT&63;
        int minutes=*(const volatile int*)(0x222fa9cu+format*36u);
        int initial=*(const volatile int*)0x222fa9cu;
        int ok=native_time_AdjustTimezone(minutes,initial,TS_FORMAT>>7,&TS.ampm,&TS.year,&TS.month,&TS.day,&TS.hour,&TS.minute);
        TS_FORMAT=(TS_FORMAT|64u)&192u;
        if(!(short)ok)time_backend_MessageBox((int)window,(const signed char*)0x2230f30,(const signed char*)0x2230f50,0x100000);
    }else if(old==202){
        native_time_ActivateEditing(window);TS_FORMAT&=191;
        if(native_time_RunFormatPicker()==1)time_backend_MessageBox((int)window,(const signed char*)0x2230f30,(const signed char*)0x2230f50,0x100000);
    }
}
