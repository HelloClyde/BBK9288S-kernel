#include "usb_cbi_status.h"
/* Original complete sense records are named by their actual key/ASC/ASCQ;
 * no unverified device-specific error-name interpretation is required. */
#define SENSE(n,key,asc,ascq) FN(n) void n(void){D8(0x1c8)=key;D8(0x1c9)=asc;D8(0x1ca)=ascq;D8(0x4c)=1;}
SENSE(native_usb_sense_03_02,3,2,0)
SENSE(native_usb_sense_03_11,3,0x11,0)
SENSE(native_usb_sense_04_00,4,0,0)
SENSE(native_usb_sense_04_08_03,4,8,3)
