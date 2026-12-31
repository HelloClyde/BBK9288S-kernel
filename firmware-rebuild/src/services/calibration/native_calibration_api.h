/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_CALIBRATION_API_H
#define NATIVE_CALIBRATION_API_H

/* The marker is stored as 25 by 25 pixels. Both the interactive marker
 * and the three fixed crosses subtract 13 from each coordinate. */
enum {
    CAL_MARKER_SIZE = 25,
    CAL_MARKER_OFFSET = 13,
    CAL_ERASE_PIXEL = 0xffff,
    CAL_INPUT_FLAG_ID = 1,
    CAL_CONTACT_BIT = 1,
    CAL_KEY_SCAN_BIT = 16,
    CAL_TOUCH_RELEASE = 3,
    CAL_TOGGLE_LIGHT = 3
};

void native_input_RunCalibration(void);
/* Both callers test the full return word. Only the sampler narrows
 * the computation result to its low byte before returning 0 or 1. */
unsigned native_input_SampleCalibrationPoints(void);
void native_input_ServiceCalibrationEvents(void);
void native_input_DrawTouchMarker(void);
#endif
