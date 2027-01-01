/* SPDX-License-Identifier: Apache-2.0 - complete original three-point solver.
 * These are raw binary32/64 words through the recovered private soft ABI.
 * Sampling, screen drawing, busy waits and standby are separate open entries.
 */
#include "native_retained_ram.h"
#include "native_input_calibration.h"
static __attribute__((always_inline)) inline unsigned half(unsigned value)
{
    return native_soft_double_to_float(native_soft_double_mul(
        native_soft_float_to_double(value),0x3fe0000000000000ULL));
}
static __attribute__((always_inline)) inline unsigned u16_float(unsigned short value)
{
    int signed_value=(short)value;
    unsigned result=native_soft_int_to_float(signed_value);
    if(signed_value<0)result=native_soft_float_add(result,0x47800000u);
    return result;
}
static __attribute__((always_inline)) inline unsigned span(unsigned short a,unsigned short b,unsigned divisor,unsigned multiply)
{
    unsigned maximum=u16_float(a>b?a:b);
    unsigned minimum=u16_float(a>b?b:a);
    unsigned distance=native_soft_float_sub(maximum,minimum);
    return multiply?native_soft_float_mul(distance,divisor):native_soft_float_div(distance,divisor);
}
__attribute__((used,noinline,section(".c_native_input_ComputeCalibration")))
unsigned native_input_ComputeCalibration(const volatile native_input_sample *points)
{
    unsigned x_error=half(native_soft_int_to_float((int)points[0].x+points[2].x-2*(int)points[1].x));
    unsigned y_error=half(native_soft_int_to_float((int)points[0].y+points[2].y-2*(int)points[1].y));
    if(native_soft_double_compare_wrapper_2(native_runtime_DoubleAbsolute(native_soft_float_to_double(x_error)),0x4080000000000000ULL)>0)return 0;
    if(native_soft_double_compare_wrapper_2(native_runtime_DoubleAbsolute(native_soft_float_to_double(y_error)),0x4080000000000000ULL)>0)return 0;
    unsigned x01=span(points[0].x,points[1].x,0x3c800000u,1);
    unsigned y01=span(points[0].y,points[1].y,0x42c00000u,0);
    unsigned x12=span(points[1].x,points[2].x,0x3c800000u,1);
    unsigned y12=span(points[1].y,points[2].y,0x42c00000u,0);
    unsigned x_scale=half(native_soft_float_add(x01,x12));
    unsigned y_scale=half(native_soft_float_add(y01,y12));
    if(native_soft_float_compare_wrapper_4(x_scale,0x42000000u)<0)return 0;
    if(native_soft_float_compare_wrapper_4(y_scale,0x41b00000u)<0)return 0;
    native_input_CalibrationScaleX=x_scale;
    native_input_CalibrationScaleY=y_scale;
    BBK_RETAINED.touch_scale_x_bits=x_scale;
    BBK_RETAINED.touch_scale_y_bits=y_scale;
    BBK_RETAINED.touch_origin_x=points[1].x;
    BBK_RETAINED.touch_origin_y=points[1].y;
    return 1;
}

/* Fixed uninitialized storage. Only existing GUI routines write it. */
__attribute__((used,aligned(4),section(".bss.native_input_CalibrationScaleX")))
__typeof__(native_input_CalibrationScaleX) native_input_CalibrationScaleX;
_Static_assert(sizeof(native_input_CalibrationScaleX)==4,"native_input_CalibrationScaleX RAM extent");
__attribute__((used,aligned(4),section(".bss.native_input_CalibrationScaleY")))
__typeof__(native_input_CalibrationScaleY) native_input_CalibrationScaleY;
_Static_assert(sizeof(native_input_CalibrationScaleY)==4,"native_input_CalibrationScaleY RAM extent");
