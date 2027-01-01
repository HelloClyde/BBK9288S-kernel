/* SPDX-License-Identifier: Apache-2.0 */
#include "native_resource_window_rom.h"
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
        TS_TEXT(dc,x,y,cell);x=ts_add(x,TS_CELL_WIDTH);
    }
    native_gui_SetBkColor(dc,native_gui_GetSysPixelIndex(15));
    native_gui_SetTextColor(dc,native_gui_GetSysPixelIndex(1));
}
TS_FN(native_time_PaintTimeFields)
void native_time_PaintTimeFields(unsigned dc,int x,int y,int row_step)
{
    int positions[TS_COLUMN_COUNT];
    _Static_assert(sizeof(positions) == sizeof(native_app_rom_system_prompts.column_x),
                   "all six field positions from the time resource");
    char date[20],clock[20];
    native_runtime_memcpy(TS_ADDR(positions),BBK_TIME_AND_HELP(column_x),sizeof(positions));
    native_runtime_memset(TS_ADDR(date),0,sizeof(date));native_runtime_memset(TS_ADDR(clock),0,sizeof(clock));
    TS_TEXT(dc,x,y,BBK_TIME_AND_HELP(date));
    int bottom=ts_add(y,row_step);TS_TEXT(dc,x,bottom,BBK_TIME_AND_HELP(time));
    unsigned field=TS_RAM.Edit.field;
    int selected_x=ts_add(x,positions[field]),selected_y=field <= TS_DAY?y:bottom;
    int width;
    if(TS_RAM.Edit.editing){unsigned digits=TS_RAM.Edit.digits;width=digits>1?(int)(digits * TS_CELL_WIDTH) : TS_CELL_WIDTH;}
    else width=field == TS_YEAR ? TS_YEAR_WIDTH : TS_FIELD_WIDTH;
    native_gui_SetBrushColor(dc,native_gui_GetSysPixelIndex(1));
    native_gui_FillBox((int)dc,selected_x,selected_y,width,TS_FIELD_HEIGHT);
    native_gui_SetBrushColor(dc,native_gui_GetSysPixelIndex(15));
    if(TS_RAM.Edit.editing){
        field=TS_RAM.Edit.field;
        if(field <= TS_DAY){
            native_runtime_sprintf(clock,(const char*)BBK_TIME_AND_HELP(clock),TS_RAM.Edit.hour,TS_RAM.Edit.minute);
            unsigned fmt=0;
            if(field == TS_YEAR){
                unsigned digits=TS_RAM.Edit.digits;
                if(digits<=1)fmt=BBK_TIME_AND_HELP(year1);else if(digits==2)fmt=BBK_TIME_AND_HELP(year2);else if(digits==3)fmt=BBK_TIME_AND_HELP(year3);
            }else fmt=field == TS_MONTH?BBK_TIME_AND_HELP(month1):BBK_TIME_AND_HELP(day1);
            if(fmt)native_runtime_sprintf(date,(const char*)fmt,TS_RAM.Edit.year,TS_RAM.Edit.month,TS_RAM.Edit.day);
        }else{
            native_runtime_sprintf(date,(const char*)BBK_TIME_AND_HELP(date_padded),TS_RAM.Edit.year,TS_RAM.Edit.month,TS_RAM.Edit.day);
            unsigned fmt=field == TS_HOUR?BBK_TIME_AND_HELP(hour1):field == TS_MINUTE?BBK_TIME_AND_HELP(minute1):0;
            if(fmt)native_runtime_sprintf(clock,(const char*)fmt,TS_RAM.Edit.hour,TS_RAM.Edit.minute);
        }
    }else{
        native_runtime_sprintf(date,(const char*)BBK_TIME_AND_HELP(date_padded),TS_RAM.Edit.year,TS_RAM.Edit.month,TS_RAM.Edit.day);
        native_runtime_sprintf(clock,(const char*)BBK_TIME_AND_HELP(clock),TS_RAM.Edit.hour,TS_RAM.Edit.minute);
    }
    native_time_DrawTextCells(dc,(const signed char*)date,ts_add(x,TS_LABEL_WIDTH),y);
    native_time_DrawTextCells(dc,(const signed char*)clock,ts_add(x,TS_LABEL_WIDTH),bottom);
}
TS_FN(native_time_PaintKeypad)
void native_time_PaintKeypad(unsigned window,unsigned dc)
{
    (void)window;
    if(!TS_RAM.Edit.keypad)return;
    native_launcher_visibility(0,0);
    _Static_assert(sizeof(native_app_rom_system_images.keypad.rows) * 4u ==
                   TS_KEYPAD_WIDTH * TS_KEYPAD_HEIGHT, "packed keypad image");
    _Static_assert(sizeof(native_app_rom_system_images.keypad_pressed.rows) * 4u ==
                   TS_KEYPAD_WIDTH * (TS_KEY_STEP_Y + TS_KEY_HEIGHT), "last pressed row");
    TS_IMAGE(dc,0,TS_KEYPAD_Y,TS_KEYPAD_WIDTH,TS_KEYPAD_HEIGHT,BBK_TIME_IMAGE(keypad));
    unsigned key=TS_RAM.Edit.key_hover;
    if(key==TS_NO_TARGET || key==TS_SELECT_24H || key==TS_SELECT_12H || key==TS_SELECT_LOCAL || key==TS_SELECT_WORLD)return;
    int x = ts_key_x(key), y = ts_key_row_y(key);
    TS_PART(dc,x,ts_add(y,TS_KEY_TOP),TS_KEY_WIDTH,TS_KEY_HEIGHT,BBK_TIME_IMAGE(keypad_pressed),x,y);
}
TS_FN(native_time_PaintChoices)
void native_time_PaintChoices(unsigned dc,int x,int y,int row_step,int label_x,short selected,const char *first,const char *second)
{
    TS_PART(dc,x,ts_add(y,2),12,12,BBK_TIME_IMAGE(choices),selected==1?12:0,0);
    TS_TEXT(dc,ts_add(ts_add(x,label_x),12),y,first);
    TS_PART(dc,x,ts_add(ts_add(y,row_step),18),12,12,BBK_TIME_IMAGE(choices),selected==0?12:0,0);
    TS_TEXT(dc,ts_add(ts_add(x,label_x),12),ts_add(ts_add(y,row_step),16),second);
}
TS_FN(native_time_InvalidateChanges)
void native_time_InvalidateChanges(unsigned window,const volatile time_settings_paint_state *old)
{
    if(old->year!=TS_RAM.Edit.year || old->month!=TS_RAM.Edit.month || old->day!=TS_RAM.Edit.day || old->hour!=TS_RAM.Edit.hour || old->minute!=TS_RAM.Edit.minute ||
        old->field!=TS_RAM.Edit.field || old->digits!=TS_RAM.Edit.digits || old->editing!=TS_RAM.Edit.editing)
        native_time_InvalidateBox(window,TS_FIELDS_X,TS_FIELDS_Y,TS_FIELDS_WIDTH,TS_FIELDS_HEIGHT);
    short old_keypad=old->keypad;
    if(!old_keypad && TS_RAM.Edit.keypad){
        native_gui_MoveWindow((int)window,0,0,TS_KEYPAD_WIDTH,TS_FULL_HEIGHT,0);
        native_time_InvalidateBox(window,0,TS_KEYPAD_Y,TS_KEYPAD_WIDTH,TS_KEYPAD_HEIGHT);
    }else if(old_keypad && !TS_RAM.Edit.keypad){
        native_gui_MoveWindow((int)window,0,0,TS_KEYPAD_WIDTH,TS_WINDOW_HEIGHT,0);
        native_time_InvalidateBox(window,0,TS_KEYPAD_Y,TS_KEYPAD_WIDTH,TS_FIELD_HEIGHT);
    }
    if(old->use24!=(short)(TS_FORMAT >> TS_24H_SHIFT)){
        native_time_InvalidateBox(window,10,83,12,30);
        native_time_InvalidateBox(window,TS_AM_X,TS_AMPM_Y,TS_AMPM_WIDTH,TS_FIELD_HEIGHT);
    }else if(!(TS_FORMAT >> TS_24H_SHIFT) && old->ampm!=TS_RAM.Edit.ampm)
        native_time_InvalidateBox(window,TS_AM_X,TS_AMPM_Y,TS_AMPM_WIDTH,TS_FIELD_HEIGHT);
    if(!old->local && ((TS_FORMAT >> TS_LOCAL_SHIFT)&1))native_time_InvalidateBox(window,10,145,12,30);
    unsigned key=old->key_hover,current=TS_RAM.Edit.key_hover;
    if((key<=TS_KEYPAD_LAST && current==TS_NO_TARGET) || (key==TS_NO_TARGET && current<=TS_KEYPAD_LAST)){
        if(key==TS_NO_TARGET)key=current;
        ts_invalidate_key(window, key);
    }
}
