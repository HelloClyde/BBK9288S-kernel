/* SPDX-License-Identifier: Apache-2.0 */
#include "native_resource_window_rom.h"
#include "native_time_city_rom.h"
#include "time_settings_abi.h"
TS_FN(native_time_HitDigitKey)
unsigned char native_time_HitDigitKey(int x,int y,volatile unsigned char *code)
{
    int base;
    if ((unsigned)y - TS_KEY_HIT_TOP < TS_KEY_HIT_HEIGHT) base = 0;
    else if ((unsigned)y - TS_KEY_HIT_BOTTOM_ROW < TS_KEY_HIT_HEIGHT) base = TS_KEYPAD_COLUMNS;
    else base = -640;
    /* The original also stores a code on a miss. Preserve the two bias
     * values and the unsigned-byte conversion even when returning 255. */
    int column = ts_div(x, TS_KEY_STEP_X);
    int left = (int)((unsigned)column * TS_KEY_STEP_X);
    int index = (x > left && x < ts_add(left, TS_KEY_HIT_RIGHT))
        ? ts_add(base,column) : ts_sub(base,80);
    *code = (unsigned char)(index == TS_KEYPAD_ZERO ? 0 : ts_add(index,1));
    return index<0?TS_NO_TARGET:(unsigned char)index;
}
TS_FN(native_time_DigitKeyPosition)
int native_time_DigitKeyPosition(volatile int *x,volatile int *y,unsigned index)
{
    if(index>TS_KEYPAD_LAST)return 0;
    /* This service reports coordinates including the title bar. */
    *x = ts_add(ts_key_x(index), 1);
    *y = index >= TS_KEYPAD_COLUMNS ? TS_KEY_HIT_BOTTOM_ROW + TS_TITLE_HEIGHT
                                    : TS_KEY_HIT_TOP + TS_TITLE_HEIGHT;
    return 1;
}
static int open_box(int x,int y,int left,int top,int width,int height)
{return x>left && x<ts_add(left,width) && y>top && y<ts_add(top,height);}
TS_FN(native_time_HitTimeFields)
int native_time_HitTimeFields(int x,int y,int left,int top,int row_step)
{
    if (open_box(x,y,left,top,TS_YEAR_WIDTH,TS_FIELD_HEIGHT) ||
        open_box(x,y,ts_add(left,TS_MONTH_OFFSET),top,TS_FIELD_WIDTH,TS_FIELD_HEIGHT) ||
        open_box(x,y,ts_add(left,TS_DAY_OFFSET),top,TS_FIELD_WIDTH,TS_FIELD_HEIGHT)) return 1;
    top = ts_add(top,row_step);
    return open_box(x,y,left,top,TS_FIELD_WIDTH,TS_FIELD_HEIGHT) ||
           open_box(x,y,ts_add(left,TS_MINUTE_OFFSET),top,TS_FIELD_WIDTH,TS_FIELD_HEIGHT);
}
TS_FN(native_time_ActivateEditing)
void native_time_ActivateEditing(unsigned window)
{
    native_launcher_visibility(1,0);native_gui_SetActiveWindow(window);
    native_time_FinishField();native_time_Edit.keypad=0;
}
TS_FN(native_time_Backspace)
void native_time_Backspace(void)
{
    TS_RAM.Edit.keypad=1;
    if(TS_RAM.Edit.editing){
        unsigned digits=TS_RAM.Edit.digits;TS_RAM.Edit.digits=digits>1?(unsigned char)(digits-1):0;
        volatile int *value=native_time_SelectedField();*value=ts_div(*value,10);
    }else{*native_time_SelectedField()=0;TS_RAM.Edit.editing=1;}
}
TS_FN(native_time_ProcessKey)
void native_time_ProcessKey(unsigned window,unsigned key)
{
    if(key==BBK_SCANCODE_BACKSPACE)native_time_Backspace();
    else if(key==BBK_SCANCODE_ENTER || key==BBK_SCANCODE_ESCAPE){
        unsigned commit=~0u;
        if(key==BBK_SCANCODE_ENTER){commit=1;TS_RAM.Edit.commit=1;}
        /* The close handler asks for confirmation when the low word is
         * zero. Enter posts 1 and Escape posts all bits set. */
        native_gui_PostMessage(window,BBK_MSG_CLOSE,commit,0);
    }else if(key==BBK_SCANCODE_CURSORBLOCKLEFT || key==BBK_SCANCODE_CURSORBLOCKRIGHT){
        unsigned field=TS_RAM.Edit.field;
        TS_RAM.Edit.field = key == BBK_SCANCODE_CURSORBLOCKLEFT
            ? (field != TS_YEAR ? field - 1 : TS_MINUTE)
            : (field == TS_MINUTE ? TS_YEAR : field + 1);
        native_time_FinishField();
    }else if(key==BBK_SCANCODE_CURSORBLOCKUP || key==BBK_SCANCODE_CURSORBLOCKDOWN){
        TS_RAM.Edit.keypad=1;TS_RAM.Edit.editing=0;TS_RAM.Edit.digits=0;
        volatile int *value=native_time_SelectedField();
        *value=key==BBK_SCANCODE_CURSORBLOCKUP?ts_add(*value,1):ts_sub(*value,1);
    }
    if(key==BBK_SCANCODE_CURSORBLOCKLEFT || key==BBK_SCANCODE_CURSORBLOCKRIGHT ||
       key==BBK_SCANCODE_CURSORBLOCKUP || key==BBK_SCANCODE_CURSORBLOCKDOWN)
        native_time_ClampInput();
}
TS_FN(native_time_ConfirmClose)
int native_time_ConfirmClose(unsigned window)
{
    native_time_ActivateEditing(window);
    const volatile time_settings_initial *s=(const volatile time_settings_initial*)native_gui_GetWindowAdditionalData(window);
    if(TS_RAM.Edit.year==s->year && TS_RAM.Edit.month==s->month && TS_RAM.Edit.day==s->day && TS_RAM.Edit.hour==s->hour && TS_RAM.Edit.minute==s->minute &&
        (TS_FORMAT >> TS_24H_SHIFT)==s->use24 && TS_RAM.Edit.ampm==(short)s->ampm && ((TS_FORMAT >> TS_LOCAL_SHIFT)&1)==s->local && (TS_FORMAT & TS_CITY_MASK)==s->city)return 1;
    int choice=native_gui_MessageBox((int)window,(const signed char*)BBK_TIME_AND_HELP(save),(const signed char*)BBK_TIME_AND_HELP(notice),0x22);
    if((unsigned)choice-6u>1)return 0;
    if(choice==6)TS_RAM.Edit.commit=1;
    return 1;
}
TS_FN(native_time_SelectFieldAt)
void native_time_SelectFieldAt(int origin_x,int top,int x,int y,int row_step)
{
    /* These edges track the width of the currently edited number. Each
     * decision retains its own volatile read of the live editor state. */
    enum {
        MONTH_X = TS_EDITOR_X + TS_MONTH_OFFSET,
        DAY_X = TS_EDITOR_X + TS_DAY_OFFSET,
        MINUTE_X = TS_EDITOR_X + TS_MINUTE_OFFSET
    };
    int year_end = TS_RAM.Edit.editing
        ? TS_EDITOR_X + TS_CELL_WIDTH + (int)((unsigned)TS_RAM.Edit.digits * TS_CELL_WIDTH)
        : MONTH_X;
    int month_end = TS_RAM.Edit.editing && TS_RAM.Edit.month <= 9 ? DAY_X - TS_CELL_WIDTH : DAY_X;
    int hour_end = TS_RAM.Edit.editing && TS_RAM.Edit.hour <= 9 ? MINUTE_X - TS_CELL_WIDTH : MINUTE_X;
    unsigned original = TS_RAM.Edit.field;
    if (origin_x != TS_EDITOR_X) x = ts_add(x, ts_sub(TS_EDITOR_X,origin_x));
    unsigned selected = TS_RAM.Edit.field;
    if (selected != TS_YEAR && open_box(x,y,TS_EDITOR_X,top,TS_YEAR_WIDTH,TS_FIELD_HEIGHT))
        selected = TS_YEAR;
    else if ((selected > TS_MONTH && x > MONTH_X && x < MONTH_X + TS_FIELD_WIDTH) ||
             (selected == TS_YEAR && x > year_end && x < ts_add(year_end,TS_FIELD_WIDTH))) {
        if (y > top && y < ts_add(top,TS_FIELD_HEIGHT)) selected = TS_MONTH;
    }
    /* A failed first-row hit continues through the remaining native tests. */
    if (selected == TS_RAM.Edit.field) {
        unsigned current = TS_RAM.Edit.field;
        int day_hit = (current > TS_DAY && x > DAY_X && x < DAY_X + TS_FIELD_WIDTH) ||
            (current == TS_YEAR && x > ts_add(year_end,TS_MINUTE_OFFSET) &&
             x < ts_add(year_end,TS_MINUTE_OFFSET + TS_FIELD_WIDTH)) ||
            (current == TS_MONTH && x > month_end && x < ts_add(month_end,TS_FIELD_WIDTH));
        if (day_hit && y > top && y < ts_add(top,TS_FIELD_HEIGHT))
            selected = TS_DAY;
        else if (current != TS_HOUR &&
                 open_box(x,y,TS_EDITOR_X,ts_add(top,row_step),TS_FIELD_WIDTH,TS_FIELD_HEIGHT))
            selected = TS_HOUR;
        else if ((((current - TS_HOUR) > 1u && x > MINUTE_X && x < MINUTE_X + TS_FIELD_WIDTH) ||
                 (current == TS_HOUR && x > hour_end && x < ts_add(hour_end,TS_FIELD_WIDTH))) &&
                 y > ts_add(top,row_step) && y < ts_add(ts_add(top,row_step),TS_FIELD_HEIGHT))
            selected = TS_MINUTE;
    }
    TS_RAM.Edit.field = (unsigned char)selected;
    if(TS_RAM.Edit.field!=original)native_time_FinishField();
}
TS_FN(native_time_SelectAmPmAt)
void native_time_SelectAmPmAt(unsigned window,int x,int y)
{
    if(TS_FORMAT >> TS_24H_SHIFT)return;
    if(!((unsigned)x - (TS_AM_X + 1) < TS_FIELD_WIDTH - 1 || (unsigned)x - (TS_PM_X + 1) < TS_FIELD_WIDTH - 1) || y <= TS_AMPM_Y || y >= TS_AMPM_Y + TS_FIELD_HEIGHT)return;
    native_time_ActivateEditing(window);TS_RAM.Edit.ampm=(unsigned)x - (TS_AM_X + 1) < TS_FIELD_WIDTH - 1?1:0;
}
TS_FN(native_time_MoveDigitHover)
void native_time_MoveDigitHover(unsigned window,int x,int y)
{
    unsigned old=TS_RAM.Edit.key_hover;unsigned char code;
    TS_RAM.Edit.key_hover=native_time_HitDigitKey(x,y,&code);
    if(TS_RAM.Edit.key_hover!=TS_RAM.Edit.key_pressed)TS_RAM.Edit.key_hover=TS_NO_TARGET;
    if(TS_RAM.Edit.key_hover!=old){
        unsigned key=TS_RAM.Edit.key_pressed;
        ts_invalidate_key(window, key);
    }
}
TS_FN(native_time_ReleaseDigitKey)
void native_time_ReleaseDigitKey(unsigned window,int x,int y)
{
    unsigned char code;TS_RAM.Edit.key_hover=native_time_HitDigitKey(x,y,&code);
    if(TS_RAM.Edit.key_hover==TS_RAM.Edit.key_pressed && TS_RAM.Edit.key_hover!=TS_NO_TARGET){
        unsigned key=0;
        if(code==TS_PAD_BACKSPACE)key=BBK_SCANCODE_BACKSPACE;
        else if(code==TS_PAD_ENTER)key=BBK_SCANCODE_ENTER;
        else if(code==TS_PAD_UP)key=BBK_SCANCODE_CURSORBLOCKUP;
        else if(code==TS_PAD_DOWN)key=BBK_SCANCODE_CURSORBLOCKDOWN;
        else if(code==TS_PAD_LEFT)key=BBK_SCANCODE_CURSORBLOCKLEFT;
        else if(code==TS_PAD_RIGHT)key=BBK_SCANCODE_CURSORBLOCKRIGHT;
        if(key)native_gui_PostMessage(window,BBK_MSG_KEYDOWN,key,0);
        else{
            TS_RAM.Edit.digits=(unsigned char)(TS_RAM.Edit.digits+1);
            volatile int *value=native_time_SelectedField();
            if(!TS_RAM.Edit.editing){*value=code;TS_RAM.Edit.editing=1;}
            else{
                *value=(int)((unsigned)*value*10u+code);
                if(native_time_InputInvalid())native_gui_PostMessage(window,BBK_MSG_KEYDOWN,BBK_SCANCODE_CURSORBLOCKRIGHT,0);
            }
        }
    }
    TS_RAM.Edit.key_hover=TS_NO_TARGET;TS_RAM.Edit.key_pressed=TS_NO_TARGET;
}
TS_FN(native_time_HitChoice)
int native_time_HitChoice(int x,int y)
{
    unsigned key=TS_NO_TARGET;
    if((unsigned)x-10u<=33u){
        if((unsigned)y-79u<=14u)key=TS_SELECT_24H;
        else if((unsigned)y-98u<=14u)key=TS_SELECT_12H;
    }
    if(key==TS_NO_TARGET && (unsigned)x-11u<=78u){
        if((unsigned)y-141u<=14u)key=TS_SELECT_LOCAL;
        else if((unsigned)y-160u<=14u)key=TS_SELECT_WORLD;
    }
    TS_RAM.Edit.key_hover=(unsigned char)key;return key!=TS_NO_TARGET;
}
TS_FN(native_time_ReleaseChoice)
void native_time_ReleaseChoice(unsigned window,int x,int y)
{
    unsigned old=TS_RAM.Edit.key_hover;native_time_HitChoice(x,y);
    if(old!=TS_RAM.Edit.key_hover)return;
    TS_RAM.Edit.key_hover=TS_NO_TARGET;
    if(old==TS_SELECT_24H){
        if(!(TS_FORMAT >> TS_24H_SHIFT)){native_time_ActivateEditing(window);native_time_To24Hour(&TS_RAM.Edit.hour,TS_RAM.Edit.ampm);TS_FORMAT |= TS_24H;}
    }else if(old==TS_SELECT_12H){
        if((TS_FORMAT >> TS_24H_SHIFT)==1){native_time_ActivateEditing(window);native_time_To12Hour(&TS_RAM.Edit.hour,&TS_RAM.Edit.ampm);TS_FORMAT &= TS_CLEAR_24H;}
    }else if(old==TS_SELECT_LOCAL){
        native_time_ActivateEditing(window);
        unsigned format=TS_FORMAT & TS_CITY_MASK;
        int minutes=*(const volatile int*)(BBK_CITY_FIELD(format,offset_minutes));
        int initial=*(const volatile int*)BBK_CITY_FIELD(0,offset_minutes);
        int ok=native_time_AdjustTimezone(minutes,initial,TS_FORMAT >> TS_24H_SHIFT,&TS_RAM.Edit.ampm,&TS_RAM.Edit.year,&TS_RAM.Edit.month,&TS_RAM.Edit.day,&TS_RAM.Edit.hour,&TS_RAM.Edit.minute);
        TS_FORMAT=(TS_FORMAT | TS_LOCAL) & TS_KEEP_FLAGS;
        if(!(short)ok)native_gui_MessageBox((int)window,(const signed char*)BBK_TIME_AND_HELP(out_of_range),(const signed char*)BBK_TIME_AND_HELP(conversion_notice),0x100000);
    }else if(old==TS_SELECT_WORLD){
        native_time_ActivateEditing(window);TS_FORMAT &= TS_CLEAR_LOCAL;
        if(native_time_RunFormatPicker()==1)native_gui_MessageBox((int)window,(const signed char*)BBK_TIME_AND_HELP(out_of_range),(const signed char*)BBK_TIME_AND_HELP(conversion_notice),0x100000);
    }
}
