/* SPDX-License-Identifier: Apache-2.0
 * Original input and calibration records. No implicit zeroing or boot
 * initializer. Mixed-width samples retain both packed input bytes. */
#ifndef NATIVE_TOUCH_STATE_H
#define NATIVE_TOUCH_STATE_H
#include "native_input_calibration.h"
#include <stddef.h>
typedef struct {
    unsigned char mode, state;
    native_input_sample raw, calibrated;
} native_touch_packet;
typedef struct {
    unsigned char index, reserved;
    unsigned short maximum, minimum, previous_maximum, previous_minimum;
} native_touch_extrema;
extern volatile native_touch_packet native_input_TouchPacket;
extern volatile native_input_sample native_input_CalibrationPoints[3];
extern volatile native_touch_extrema native_input_AxisFilter;
extern volatile unsigned native_input_AxisSum;
extern volatile unsigned char native_input_AxisReset[2];
/* Vector 70 selects 16 samples. The firmware strides 200 bytes between
 * axis buffers. Only the 16 observed samples are claimed in each, and
 * the IRQ keeps its original integer byte offset for a changed count. */
extern volatile unsigned short native_input_SamplesX[16], native_input_SamplesY[16];
extern volatile native_input_sample native_input_FilteredPoint;
_Static_assert(offsetof(native_touch_packet,state)==1 &&
               offsetof(native_touch_packet,raw)==2 &&
               offsetof(native_touch_packet,calibrated)==6 &&
               sizeof(native_touch_packet)==10,"pointer packet offsets");
_Static_assert(offsetof(native_touch_extrema,maximum)==2 &&
               offsetof(native_touch_extrema,minimum)==4 &&
               offsetof(native_touch_extrema,previous_maximum)==6 &&
               offsetof(native_touch_extrema,previous_minimum)==8 &&
               sizeof(native_touch_extrema)==10,"filter extrema offsets");
_Static_assert(sizeof(native_input_sample)==4 && offsetof(native_input_sample,y)==2,"xy pair");
/* Fixed views retain the C33 literal materialization sequence. */
#define TOUCH_FIXED_TouchPacket (*(__typeof__(native_input_TouchPacket) *)0x229230cu)
#define TOUCH_FIXED_CalibrationPoints (*(__typeof__(native_input_CalibrationPoints) *)0x2292328u)
#define TOUCH_FIXED_AxisFilter (*(__typeof__(native_input_AxisFilter) *)0x2292364u)
#define TOUCH_FIXED_AxisSum (*(__typeof__(native_input_AxisSum) *)0x2292374u)
#define TOUCH_FIXED_AxisReset (*(__typeof__(native_input_AxisReset) *)0x2292378u)
#define TOUCH_FIXED_SamplesX (*(__typeof__(native_input_SamplesX) *)0x2292380u)
#define TOUCH_FIXED_SamplesY (*(__typeof__(native_input_SamplesY) *)0x2292448u)
#define TOUCH_FIXED_FilteredPoint (*(__typeof__(native_input_FilteredPoint) *)0x2292514u)
#endif
