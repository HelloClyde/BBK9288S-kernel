/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_INPUT_CALIBRATION_H
#define NATIVE_INPUT_CALIBRATION_H
#include "native_runtime_soft.h"
typedef struct { unsigned short x,y; } native_input_sample;
_Static_assert(sizeof(native_input_sample)==4,"three u16 point pairs");
extern unsigned native_input_ComputeCalibration(const volatile native_input_sample *points);
extern sf_u64 native_runtime_DoubleAbsolute(sf_u64 value);
extern volatile unsigned native_input_CalibrationScaleX,native_input_CalibrationScaleY;
extern volatile unsigned native_input_BootScaleX,native_input_BootScaleY;
extern volatile unsigned short native_input_BootOriginX,native_input_BootOriginY;
#endif
