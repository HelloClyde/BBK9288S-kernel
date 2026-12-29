/* 020092CA..02009378. Wait for release, sample and restore the pending wake flags. */
#include "native_key_scan_ram.h"
#include "native_touch_state.h"
#include "native_pointer_state.h"
#include "native_system_core_backends.h"
#define CAL_FRONT_FN(n) __attribute__((used,noinline,section(".c_" #n)))

CAL_FRONT_FN(native_input_RunCalibration)
void native_input_RunCalibration(void)
{
    /* Poll only the first byte of contact. Reset the complete word after
     * accepting a sample. Read the light state again after sampling because the
     * event loop may toggle the light while waiting for release. */
    const volatile unsigned char *contact=(const volatile unsigned char*)&native_input_activity.contact;
    unsigned resume_key_scan=0,resume_contact=0;
    if(native_key_scan_started){
        resume_key_scan=1;
        while(native_key_scan_started){}
    }
    native_input_pointer_state.key_state=0;
    if(*contact){
        resume_contact=1;
        while(*contact){}
    }
    native_input_pointer_state.backlight=native_backlight_get()!=0;
    (void)native_gui_SaveScreen();
    native_input_ClearCalibrationScreen();
    while(native_input_SampleCalibrationPoints()==0){}
    native_input_TouchPacket.mode=0;
    native_input_activity.contact=0;
    native_gui_event_AcknowledgeTouch();
    (void)native_gui_RestoreScreen();
    if(resume_key_scan)(void)native_ros_iset_flg(CAL_INPUT_FLAG_ID,CAL_KEY_SCAN_BIT);
    if(resume_contact)(void)native_ros_iset_flg(CAL_INPUT_FLAG_ID,CAL_CONTACT_BIT);
    native_launcher_backlight_notify(native_input_pointer_state.backlight);
}
