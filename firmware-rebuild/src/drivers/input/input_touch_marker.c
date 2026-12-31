/* SPDX-License-Identifier: Apache-2.0 */
#include "native_calibration_api.h"
#include "native_rom_tail_views.h"
#include "native_screen_layout.h"
#include "native_pointer_state.h"
#include "native_gui_boot.h"
#include "native_input_draw.h"
#include "native_input_pixels.h"
#include "gui_event_internal.h"

BOOT_FN(native_input_DrawTouchMarker)
void native_input_DrawTouchMarker(void)
{
    unsigned short point[2];
    /* A rejected coordinate leaves the original local words undefined.
     * Do not turn uninitialised stack bytes into screen addresses. */
    if(!native_gui_event_ReadTouchCoordinates(point))return;
    int old_x=(short)native_input_pointer_state.x;
    if(old_x){
        int old_y=(short)native_input_pointer_state.y;
        if(old_y)native_input_FillCalibrationRect(old_x,old_y,CAL_MARKER_SIZE,CAL_MARKER_SIZE,(unsigned)CAL_ERASE_PIXEL);
    }
    native_input_BlitCalibrationBox((volatile unsigned char*)BOOT_W(BBK_LCD_SHADOW_ADDR),
        point[0]-CAL_MARKER_OFFSET,point[1]-CAL_MARKER_OFFSET,CAL_MARKER_SIZE,CAL_MARKER_SIZE,(const unsigned char*)BBK_ROM_INPUT(marker));
    native_input_pointer_state.x=(unsigned short)(point[0]-CAL_MARKER_OFFSET);
    native_input_pointer_state.y=(unsigned short)(point[1]-CAL_MARKER_OFFSET);
}
