/* SPDX-License-Identifier: Apache-2.0 */
#include "native_resource_window_rom.h"
#include "time_settings_abi.h"
TS_FN(native_time_settings)
int native_time_settings(int parent)
{
    (void)parent;native_time_ResetInputState();
    native_time_ReadClock(&TS_RAM.Edit.second,&TS_RAM.Edit.minute,&TS_RAM.Edit.hour,&TS_RAM.Edit.day,&TS_RAM.Edit.month,&TS_RAM.Edit.year);
    if(!(TS_FORMAT >> TS_24H_SHIFT))native_time_To12Hour(&TS_RAM.Edit.hour,&TS_RAM.Edit.ampm);
    time_settings_initial initial;native_time_SaveInitial(&initial);
    native_gui_main_create create;native_message msg;
    native_time_BuildWindow(&create,native_time_WindowProc,BBK_TIME_AND_HELP(title),0,TS_ADDR(&initial));
    unsigned window=native_gui_CreateMainWindow(&create);
    if(window==~0u)return -1;
    while(native_gui_GetMessage(&msg,window)){native_gui_TranslateMessage(&msg);native_gui_DispatchMessage(&msg);}
    native_gui_MainWindowCleanup(window);
    if(TS_RAM.Edit.commit){
        if(!(TS_FORMAT >> TS_24H_SHIFT))native_time_To24Hour(&TS_RAM.Edit.hour,TS_RAM.Edit.ampm);
        native_time_WriteClock((unsigned)TS_RAM.Edit.second,(unsigned)TS_RAM.Edit.minute,(unsigned)TS_RAM.Edit.hour,(unsigned)TS_RAM.Edit.day,(unsigned)TS_RAM.Edit.month,(unsigned)TS_RAM.Edit.year);
        native_alarm_GetNewestAlarmInfo();
    }else native_time_RestoreFormat(&initial);
    return 0;
}
/* Two independently proved public source contracts share the stock machine
 * entry. Only the exact GUI Timesetup slot points at this ordinary C adapter;
 * AppEntry16 retains PFUN int(int). It is not another original entry. */
__attribute__((used,noinline)) int native_time_settings_API(void){return native_time_settings(0);}
