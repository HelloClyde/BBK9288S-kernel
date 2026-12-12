#ifndef PRIVATE_USB_CBI_STATUS_H
#define PRIVATE_USB_CBI_STATUS_H
#include "usb_task_abi.h"
void native_usb_cbi_step(void),native_usb_cbi_status_start(void),native_usb_cbi_status_wait(void);
void native_usb_sense_03_02(void),native_usb_sense_03_11(void),native_usb_sense_04_00(void),native_usb_sense_04_08_03(void);
#endif
