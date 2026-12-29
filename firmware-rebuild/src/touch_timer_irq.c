/* SPDX-License-Identifier: Apache-2.0
 * Touch sampling timer vector 42. GPIO vector 70 primes the first sample.
 * The controller bus protocol is shared with the cold boot touch routines. */
#include "native_ros_flag_calls.h"
#include "native_interrupt_entry.h"
#include "native_key_scan_ram.h"
#include "native_touch_state.h"
#include "native_board_registers.h"
#include "native_boot_io.h"
#include "native_settings_record.h"
#include "native_gui_boot.h"
#include "physical_read_cpu.h"
#include "gui_event_internal.h"
void native_gui_boot_TouchCommand(unsigned);
unsigned native_gui_boot_TouchRead(void);
unsigned char native_input_FilterTouchAxis(const volatile unsigned short *,volatile unsigned short *);
int native_gui_font_Abs(int);

#define COUNT BOOT_B(BBK_IO_POINTER_THRESHOLD)
#define PHASE BOOT_B(BBK_IO_POINTER_PHASE)
#define POSITION BOOT_B(BBK_IO_POINTER_INDEX)
#define STATE TOUCH_FIXED_TouchPacket.state
#define X TOUCH_FIXED_TouchPacket.raw.x
#define Y TOUCH_FIXED_TouchPacket.raw.y
#define RAW_X ((unsigned)native_input_SamplesX)
#define RAW_Y ((unsigned)native_input_SamplesY)
#define FILTERED_X TOUCH_FIXED_FilteredPoint.x
#define FILTERED_Y TOUCH_FIXED_FilteredPoint.y

static __attribute__((always_inline)) inline void restart_inactivity(void)
{
    BOOT_B(BBK_IO_BOARD_INTERVAL2)=native_settings_Record.auto_power;
    BOOT_B(BBK_IO_BOARD_INTERVAL4)=native_settings_Record.auto_backlight;
    BOOT_B(BBK_IO_BOARD_INTERVAL6)=native_settings_Record.backlight;
    BOOT_B(BBK_IO_BOARD_EVENT4)=0;
    BOOT_B(BBK_IO_BOARD_EVENT6)=0;
    BOOT_B(BBK_IO_BOARD_EVENT8)=0;
}

static __attribute__((always_inline)) inline void update_position(void)
{
    if(!native_input_FilterTouchAxis((const volatile unsigned short *)RAW_X,&FILTERED_X) ||
       !native_input_FilterTouchAxis((const volatile unsigned short *)RAW_Y,&FILTERED_Y))return;
    unsigned state=STATE;
    if(!state){
        if(BOOT_B(BBK_IO_POINTER_SAMPLING_MODE)==1)C33_TIMERS[3].second=0x100;
        else if(BOOT_B(BBK_IO_POINTER_SAMPLING_MODE)==2)C33_TIMERS[3].second=0x753;
        else C33_TIMERS[3].second=0x3a9;
        X=FILTERED_X;
        Y=FILTERED_Y;
        STATE=1;
        BOOT_W(BBK_ACTIVITY_ADDR(contact))=1;
        restart_inactivity();
        if(native_settings_Record.key_tone)native_gui_power_RequestKeyTone(30);
    }else{
        if(state==3)return;
        int old_x=X;
        if(native_gui_font_Abs(old_x-FILTERED_X)<=47){
            int old_y=Y;
            if(native_gui_font_Abs(old_y-FILTERED_Y)<=47){
                BOOT_B(BBK_IO_POINTER_ADC9)=0;
                return;
            }
        }
        X=FILTERED_X;
        Y=FILTERED_Y;
        STATE=2;
        restart_inactivity();
    }
    (void)native_ros_iset_flg(1,1);
}

C33_IRQ_BODY(native_input_TouchTimerIRQ)
void native_input_TouchTimerIRQ_body(void)
{
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[3]),6);
    physical_atomic_set(C33_REG_ADDR(C33_TIMERS[3].control),1);
    physical_atomic_clear(C33_REG_ADDR(C33_TIMERS[3].control),0);
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[7]),4);
    unsigned phase=PHASE;
    if(phase==1 || phase==2){
        PHASE=phase==1?2:0;
        POSITION=0;
        if(COUNT){
            unsigned index=POSITION;
            unsigned count=COUNT;
            do {
                native_gui_boot_TouchCommand(phase==1?0x93u:0xd3u);
                unsigned sample=native_gui_boot_TouchRead();
                BOOT_H((phase==1?RAW_Y:RAW_X)+2u*(unsigned char)index)=sample;
                ++index;
            }while((unsigned char)index<count);
            POSITION=index;
        }
        /* Keep the trailing conversion even though its data are unused. */
        native_gui_boot_TouchCommand(phase==1?0xd3u:0x90u);
        (void)native_gui_boot_TouchRead();
    }else PHASE=1;

    if(!PHASE){
        BOOT_B(BBK_IO_POINTER_ADC9)=0;
        update_position();
        if(C33_PORTS.pins[1]&0x40u){
            physical_atomic_set(C33_REG_ADDR(C33_PORTS.pins[5]),1);
            physical_atomic_clear(C33_REG_ADDR(C33_TIMERS[3].control),0);
            if(STATE){
                STATE=3;
                (void)native_ros_iset_flg(1,1);
            }else native_gui_event_AcknowledgeTouch();
            BOOT_B(BBK_IO_POINTER_ADC9)=0;
            BOOT_W(BBK_ACTIVITY_ADDR(contact))=0;
            return;
        }
    }
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[3]),6);
    physical_atomic_set(C33_REG_ADDR(C33_TIMERS[3].control),1);
    physical_atomic_set(C33_REG_ADDR(C33_TIMERS[3].control),0);
}

C33_ROS_IRQ(native_input_TouchTimerIRQ)

/* Runtime state shared between GPIO, timer, GUI and calibration. */
__attribute__((used,aligned(4),section(".bss.native_input_TouchPacket")))
__typeof__(native_input_TouchPacket) native_input_TouchPacket;
_Static_assert(sizeof(native_input_TouchPacket)==10,"TouchPacket extent");
__attribute__((used,aligned(4),section(".bss.native_input_CalibrationPoints")))
__typeof__(native_input_CalibrationPoints) native_input_CalibrationPoints;
_Static_assert(sizeof(native_input_CalibrationPoints)==12,"CalibrationPoints extent");
__attribute__((used,aligned(4),section(".bss.native_input_AxisFilter")))
__typeof__(native_input_AxisFilter) native_input_AxisFilter;
_Static_assert(sizeof(native_input_AxisFilter)==10,"AxisFilter extent");
__attribute__((used,aligned(4),section(".bss.native_input_AxisSum")))
__typeof__(native_input_AxisSum) native_input_AxisSum;
_Static_assert(sizeof(native_input_AxisSum)==4,"AxisSum extent");
__attribute__((used,aligned(2),section(".bss.native_input_AxisReset")))
__typeof__(native_input_AxisReset) native_input_AxisReset;
_Static_assert(sizeof(native_input_AxisReset)==2,"AxisReset extent");
__attribute__((used,aligned(4),section(".bss.native_input_SamplesX")))
__typeof__(native_input_SamplesX) native_input_SamplesX;
_Static_assert(sizeof(native_input_SamplesX)==32,"SamplesX extent");
__attribute__((used,aligned(4),section(".bss.native_input_SamplesY")))
__typeof__(native_input_SamplesY) native_input_SamplesY;
_Static_assert(sizeof(native_input_SamplesY)==32,"SamplesY extent");
__attribute__((used,aligned(4),section(".bss.native_input_FilteredPoint")))
__typeof__(native_input_FilteredPoint) native_input_FilteredPoint;
_Static_assert(sizeof(native_input_FilteredPoint)==4,"FilteredPoint extent");
