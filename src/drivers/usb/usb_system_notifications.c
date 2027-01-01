#include "usb_task_abi.h"
FN(native_usb_system_notify) int native_usb_system_notify(int id,volatile ros_mail_message *message)
{
    int result=native_ros_snd_msg(id,message);
    if(!result)native_ros_set_flg(BBK_INPUT_FLAGS,BBK_INPUT_SYSTEM);
    return result;
}
FN(native_usb_system_busy) int native_usb_system_busy(void){return 0;}
/*0207D038 refresh_cache belongs to the separately frozen FS cache13 family.*/
