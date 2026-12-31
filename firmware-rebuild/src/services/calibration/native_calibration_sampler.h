/* Original calibration acquisition/event consumer contracts, private only. */
#ifndef NATIVE_CALIBRATION_SAMPLER_H
#define NATIVE_CALIBRATION_SAMPLER_H
#include "native_calibration_api.h"
#include "native_ros_flag_calls.h"
#include "native_input_calibration.h"
#include "native_input_pixels.h"
#include "native_input_draw.h"
#include "gui_event_internal.h"
/* Actual low14 has no incoming GPR arguments; its body is a separate IRAM
 * self-refresh/HALT2 service, not an ordinary wait-return substitute. */
void native_input_EnterIdleHalt2(void);
unsigned native_backlight_set(unsigned);
#endif
