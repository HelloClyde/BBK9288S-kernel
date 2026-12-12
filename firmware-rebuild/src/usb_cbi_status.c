#include "usb_cbi_status.h"
FN(native_usb_cbi_status_start) void native_usb_cbi_status_start(void)
{
    if(D8(0x36)!=2){
        P8(0x25)|=64;D8(0x36)=3;D8(0x34)=3;D8(0x32)=3;D8(0x33)=3;return;
    }
    u32 status=P8(8);P8(8)=status;status=P8(9);P8(9)=status;D8(0x34)=1;
    P8(0x81)|=4;P8(0x82)|=2;P8(0x83)=0;P8(0x83)=D8(0x4c);
    P8(0x82)&=0xfd;P8(0x81)&=0xfb;P8(0x42)|=64;P8(0x42)&=0xfd;D8(0x17f)=0;
}
FN(native_usb_cbi_status_wait) void native_usb_cbi_status_wait(void)
{
    u32 event=D8(0x17f);
    if(event==4){D8(0x17f)=0;D8(0x79)=0;D8(0x36)=0;D8(0x34)=2;return;}
    if(event==6){D8(0x17f)=0;if(P8(0x42)&1)native_usb_backend_diagnostic(4);return;}
    if(!(P8(8)&8)){if(!(P8(9)&4))return;}
    P8(8)=8;P8(9)=4;u32 retries=(u8)(D8(0x79)+1);D8(0x79)=retries;
    if(retries<=2)return;
    D8(0x17f)=0;D8(0x79)=0;P8(0x26)|=4;P8(0x42)&=0xbf;P8(0x42)|=2;
    P8(0x40)|=1;P8(0x41)|=1;D8(0x4c)=2;D8(0x32)=3;D8(0x33)=3;D8(0x34)=0;
}
FN(native_usb_cbi_step) void native_usb_cbi_step(void)
{
    static void (*const callbacks[2])(void)={native_usb_cbi_status_start,native_usb_cbi_status_wait};
    u32 state=D8(0x34);
    if(state>1){native_usb_backend_diagnostic(3);state=D8(0x34);}
    /* Factory also indexes after the HALT continuation. Strict execution
     * requires state0/1 at this exact read; still-invalid continuation is
     * original out-of-table execution, separately preserved as prefix proof. */
    callbacks[state]();
}
