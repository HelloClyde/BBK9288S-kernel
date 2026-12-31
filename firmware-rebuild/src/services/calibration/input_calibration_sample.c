/* Complete original02008950..02008BA0, including three real release waits. */
#include "native_rom_tail_views.h"
#include "native_touch_state.h"
#include "native_screen_layout.h"
#include "native_pointer_state.h"
#include "native_calibration_sampler.h"
#include "calibration_cpu.h"
#define SAMPLE_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define SAMPLE_HALF(a) (*(volatile unsigned short *)(a))
#define SAMPLE_WORD(a) (*(volatile unsigned *)(a))
static __attribute__((always_inline)) inline void cross(unsigned point)
{
    unsigned x=SAMPLE_HALF(BBK_ROM_INPUT(points[0].x)+sizeof(struct RomTouchPoint)*point),y=SAMPLE_HALF(BBK_ROM_INPUT(points[0].y)+sizeof(struct RomTouchPoint)*point);
    native_input_BlitCalibrationBox((volatile unsigned char *)SAMPLE_WORD(BBK_LCD_SHADOW_ADDR),
        (int)x-CAL_MARKER_OFFSET,(int)y-CAL_MARKER_OFFSET,CAL_MARKER_SIZE,CAL_MARKER_SIZE,(const unsigned char *)BBK_ROM_INPUT(marker));
}
static __attribute__((always_inline)) inline void erase_cross(unsigned point)
{
    unsigned x=SAMPLE_HALF(BBK_ROM_INPUT(points[0].x)+sizeof(struct RomTouchPoint)*point),y=SAMPLE_HALF(BBK_ROM_INPUT(points[0].y)+sizeof(struct RomTouchPoint)*point);
    native_input_FillCalibrationRect((short)(x-(unsigned)CAL_MARKER_OFFSET),(short)(y-(unsigned)CAL_MARKER_OFFSET),CAL_MARKER_SIZE,CAL_MARKER_SIZE,(unsigned)CAL_ERASE_PIXEL);
}
static __attribute__((always_inline)) inline void wait_and_capture(unsigned slot)
{
    while(TOUCH_FIXED_TouchPacket.state!=CAL_TOUCH_RELEASE)native_input_ServiceCalibrationEvents();
    TOUCH_FIXED_TouchPacket.state=0;
    TOUCH_FIXED_CalibrationPoints[slot].x=TOUCH_FIXED_TouchPacket.raw.x;
    TOUCH_FIXED_CalibrationPoints[slot].y=TOUCH_FIXED_TouchPacket.raw.y;
}

SAMPLE_FN(native_input_SampleCalibrationPoints)
unsigned native_input_SampleCalibrationPoints(void)
{
    native_input_pointer_state.sampling_mode=0;
    native_gui_event_AcknowledgeTouch();
    native_input_DrawCalibrationText(56,50,(const unsigned char *)BBK_ROM_INPUT(tap_prompt));
    native_input_DrawCalibrationText(32,70,(const unsigned char *)BBK_ROM_INPUT(cross_prompt));
    /* Acquisition order is 0, 2, 1. Store by point index, not arrival order. */
    cross(0);
    TOUCH_FIXED_TouchPacket.state=0;
    TOUCH_FIXED_TouchPacket.mode=0;
    (void)native_ros_clr_flg(CAL_INPUT_FLAG_ID,0);
    wait_and_capture(0);

    (void)native_ros_clr_flg(CAL_INPUT_FLAG_ID,0);
    calibration_clear_control_bit0();
    erase_cross(0);
    cross(2);
    native_gui_event_AcknowledgeTouch();
    wait_and_capture(2);

    (void)native_ros_clr_flg(CAL_INPUT_FLAG_ID,0);
    calibration_clear_control_bit0();
    erase_cross(2);
    cross(1);
    native_gui_event_AcknowledgeTouch();
    wait_and_capture(1);

    erase_cross(1);
    native_input_FillCalibrationRect(0,50,159,66,(unsigned)CAL_ERASE_PIXEL);
    (void)native_ros_clr_flg(CAL_INPUT_FLAG_ID,0);
    if((unsigned char)native_input_ComputeCalibration(TOUCH_FIXED_CalibrationPoints)){
        native_input_pointer_state.sampling_mode=0;
        return 1;
    }
    return 0;
}
