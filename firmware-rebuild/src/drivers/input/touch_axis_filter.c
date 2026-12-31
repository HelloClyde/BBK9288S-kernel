/* SPDX-License-Identifier: Apache-2.0
 * Stock 02009378 converts one axis using the timer IRQ scratch fields.
 * The record highs/lows have history, not true second extrema. */
#include "native_touch_state.h"
#include "native_boot_io.h"
#include "native_gui_boot.h"
#include "native_runtime_integer.h"
#define INDEX TOUCH_FIXED_AxisFilter.index
#define MAXIMUM TOUCH_FIXED_AxisFilter.maximum
#define MINIMUM TOUCH_FIXED_AxisFilter.minimum
#define PREV_MAX TOUCH_FIXED_AxisFilter.previous_maximum
#define PREV_MIN TOUCH_FIXED_AxisFilter.previous_minimum
#define TOTAL TOUCH_FIXED_AxisSum
#define SAMPLE_COUNT BOOT_B(BBK_IO_POINTER_THRESHOLD)

BOOT_FN(native_input_FilterTouchAxis)
unsigned char native_input_FilterTouchAxis(const volatile unsigned short *samples,
                                          volatile unsigned short *result)
{
    TOUCH_FIXED_AxisReset[1]=0;
    TOUCH_FIXED_AxisReset[0]=0;
    /* Discard sample zero after the axis change. */
    unsigned first=*++samples;
    TOTAL=first;
    PREV_MIN=first;
    PREV_MAX=first;
    MINIMUM=first;
    MAXIMUM=first;
    INDEX=2;
    unsigned count=SAMPLE_COUNT;
    if(count>2){
        unsigned char next;
        do {
            ++samples;
            unsigned value=*samples;
            if(value>MAXIMUM){
                PREV_MAX=MAXIMUM;
                MAXIMUM=*samples;
            }else if(value<MINIMUM){
                PREV_MIN=MINIMUM;
                MINIMUM=*samples;
            }
            unsigned addend=*samples;
            TOTAL=TOTAL+addend;
            next=(unsigned char)(INDEX+1u);
            INDEX=next;
        }while(next<count);
    }
    int high=PREV_MAX;
    int low=PREV_MIN;
    if(high-low>63 || PREV_MAX>0x1ff0u)return 0;
    unsigned top=MAXIMUM;
    unsigned numerator=TOTAL-top;
    numerator-=MINIMUM;
    /* Same word helper and fresh count, even for small counts or wrap. */
    *result=(unsigned short)native_runtime_signed_divide(numerator,SAMPLE_COUNT-3u);
    return 1;
}
