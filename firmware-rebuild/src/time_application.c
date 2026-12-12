/* SPDX-License-Identifier: Apache-2.0 */
#include "time_settings_abi.h"
TS_FN(native_time_settings)
int native_time_settings(int parent)
{
    (void)parent;native_time_ResetInputState();
    native_time_ReadClock(&TS.second,&TS.minute,&TS.hour,&TS.day,&TS.month,&TS.year);
    if(!(TS_FORMAT>>7))native_time_To12Hour(&TS.hour,&TS.ampm);
    time_settings_initial initial;native_time_SaveInitial(&initial);
    native_gui_main_create create;native_message msg;
    native_time_BuildWindow(&create,native_time_WindowProc,0x2230fa0,0,TS_ADDR(&initial));
    unsigned window=native_gui_CreateMainWindow(&create);
    if(window==~0u)return -1;
    while(native_gui_GetMessage(&msg,window)){native_gui_TranslateMessage(&msg);native_gui_DispatchMessage(&msg);}
    native_gui_MainWindowCleanup(window);
    if(TS.commit){
        if(!(TS_FORMAT>>7))native_time_To24Hour(&TS.hour,TS.ampm);
        native_time_WriteClock((unsigned)TS.second,(unsigned)TS.minute,(unsigned)TS.hour,(unsigned)TS.day,(unsigned)TS.month,(unsigned)TS.year);
        time_backend_GetNewestAlarmInfo();
    }else native_time_RestoreFormat(&initial);
    return 0;
}
/* Two independently proved public source contracts share the stock machine
 * entry. Only the exact GUI Timesetup slot points at this ordinary C adapter;
 * AppEntry16 retains PFUN int(int). It is not another original entry. */
__attribute__((used,noinline)) int native_time_settings_API(void){return native_time_settings(0);}
