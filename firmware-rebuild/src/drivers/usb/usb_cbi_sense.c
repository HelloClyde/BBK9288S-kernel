#include "usb_cbi_status.h"
#include "native_usb_command_result.h"
/* Original complete sense records are named by their actual key/ASC/ASCQ;
 * no unverified device-specific error-name interpretation is required. */
#define SENSE(n,k,a,q) FN(n) void n(void) { usb_publish_sense(k,a,q,USB_RESULT_FAILED); }
SENSE(native_usb_sense_03_02,3,2,0)
SENSE(native_usb_sense_03_11,3,0x11,0)
SENSE(native_usb_sense_04_00,4,0,0)
SENSE(native_usb_sense_04_08_03,4,8,3)
