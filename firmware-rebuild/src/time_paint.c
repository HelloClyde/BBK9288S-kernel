/* SPDX-License-Identifier: Apache-2.0 */
#include "time_settings_abi.h"
TS_FN(native_time_DrawTextCells)
void native_time_DrawTextCells(unsigned dc,const signed char *text,int x,int y)
{
    signed char cell[2];cell[1]=0;
    while(*text){
        cell[0]=*text++;
        (void)native_gui_GetPixel((volatile struct native_gui_device_context*)dc,ts_add(x,4),ts_add(y,8));
        unsigned pixel=native_gui_GetPixel((volatile struct native_gui_device_context*)dc,ts_add(x,4),ts_add(y,8));
        unsigned background=native_gui_GetSysPixelIndex(15);
        if(pixel==background){
            native_gui_SetBkColor(dc,native_gui_GetSysPixelIndex(15));
            native_gui_SetTextColor(dc,native_gui_GetSysPixelIndex(1));
        }else{
            native_gui_SetBkColor(dc,native_gui_GetSysPixelIndex(1));
            native_gui_SetTextColor(dc,native_gui_GetSysPixelIndex(15));
        }
        TS_TEXT(dc,x,y,cell);x=ts_add(x,8);
    }
    native_gui_SetBkColor(dc,native_gui_GetSysPixelIndex(15));
    native_gui_SetTextColor(dc,native_gui_GetSysPixelIndex(1));
}
TS_FN(native_time_PaintTimeFields)
void native_time_PaintTimeFields(unsigned dc,int x,int y,int row_step)
{
    int positions[6];char date[20],clock[20];
    native_runtime_memcpy(TS_ADDR(positions),0x2230e8c,24);
    native_runtime_memset(TS_ADDR(date),0,20);native_runtime_memset(TS_ADDR(clock),0,20);
    TS_TEXT(dc,x,y,0x2230ea4);
    int bottom=ts_add(y,row_step);TS_TEXT(dc,x,bottom,0x2230eac);
    unsigned field=TS.field;
    int selected_x=ts_add(x,positions[field]),selected_y=field<=2?y:bottom;
    int width;
    if(TS.editing){unsigned digits=TS.digits;width=digits>1?(int)(digits*8u):8;}
    else width=field==0?32:16;
    native_gui_SetBrushColor(dc,native_gui_GetSysPixelIndex(1));
    time_backend_FillBox((int)dc,selected_x,selected_y,width,16);
    native_gui_SetBrushColor(dc,native_gui_GetSysPixelIndex(15));
    if(TS.editing){
        field=TS.field;
        if(field<=2){
            time_backend_format(clock,(const char*)0x2230eb4,TS.hour,TS.minute);
            unsigned fmt=0;
            if(field==0){
                unsigned digits=TS.digits;
                if(digits<=1)fmt=0x2230ec0;else if(digits==2)fmt=0x2230ed0;else if(digits==3)fmt=0x2230ee0;
            }else fmt=field==1?0x2230ef0:0x2230f00;
            if(fmt)time_backend_format(date,(const char*)fmt,TS.year,TS.month,TS.day);
        }else{
            time_backend_format(date,(const char*)0x2230f10,TS.year,TS.month,TS.day);
            unsigned fmt=field==3?0x2230f20:field==4?0x2230f28:0;
            if(fmt)time_backend_format(clock,(const char*)fmt,TS.hour,TS.minute);
        }
    }else{
        time_backend_format(date,(const char*)0x2230f10,TS.year,TS.month,TS.day);
        time_backend_format(clock,(const char*)0x2230eb4,TS.hour,TS.minute);
    }
    native_time_DrawTextCells(dc,(const signed char*)date,ts_add(x,40),y);
    native_time_DrawTextCells(dc,(const signed char*)clock,ts_add(x,40),bottom);
}
TS_FN(native_time_PaintKeypad)
void native_time_PaintKeypad(unsigned window,unsigned dc)
{
    (void)window;
    if(!TS.keypad)return;
    native_launcher_visibility(0,0);
    TS_IMAGE(dc,0,184,160,36,0x22302e4);
    unsigned key=TS.key_hover;
    if(key==255 || key==101 || key==102 || key==201 || key==202)return;
    int x=(int)((key&7u)*20u),y=(int)((key>>3)*18u);
    TS_PART(dc,x,ts_add(y,185),19,17,0x2230894,x,y);
}
TS_FN(native_time_PaintChoices)
void native_time_PaintChoices(unsigned dc,int x,int y,int row_step,int label_x,short selected,const char *first,const char *second)
{
    TS_PART(dc,x,ts_add(y,2),12,12,0x2230e1c,selected==1?12:0,0);
    TS_TEXT(dc,ts_add(ts_add(x,label_x),12),y,first);
    TS_PART(dc,x,ts_add(ts_add(y,row_step),18),12,12,0x2230e1c,selected==0?12:0,0);
    TS_TEXT(dc,ts_add(ts_add(x,label_x),12),ts_add(ts_add(y,row_step),16),second);
}
TS_FN(native_time_InvalidateChanges)
void native_time_InvalidateChanges(unsigned window,const volatile time_settings_paint_state *old)
{
    if(old->year!=TS.year || old->month!=TS.month || old->day!=TS.day || old->hour!=TS.hour || old->minute!=TS.minute ||
        old->field!=TS.field || old->digits!=TS.digits || old->editing!=TS.editing)
        native_time_InvalidateBox(window,50,12,80,38);
    short old_keypad=old->keypad;
    if(!old_keypad && TS.keypad){
        time_backend_MoveWindow((int)window,0,0,160,240,0);
        native_time_InvalidateBox(window,0,184,160,36);
    }else if(old_keypad && !TS.keypad){
        time_backend_MoveWindow((int)window,0,0,160,220,0);
        native_time_InvalidateBox(window,0,184,160,16);
    }
    if(old->flag7!=(short)(TS_FORMAT>>7)){
        native_time_InvalidateBox(window,10,83,12,30);
        native_time_InvalidateBox(window,60,98,40,16);
    }else if(!(TS_FORMAT>>7) && old->ampm!=TS.ampm)
        native_time_InvalidateBox(window,60,98,40,16);
    if(!old->flag6 && ((TS_FORMAT>>6)&1))native_time_InvalidateBox(window,10,145,12,30);
    unsigned key=old->key_hover,current=TS.key_hover;
    if((key<=15 && current==255) || (key==255 && current<=15)){
        if(key==255)key=current;
        native_time_InvalidateBox(window,(int)((key&7u)*20u),(int)((key>>3)*18u+185u),19,17);
    }
}
