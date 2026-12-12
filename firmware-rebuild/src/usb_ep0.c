#include "usb_control_abi.h"
FN(native_usb_ep0_setup) void native_usb_ep0_setup(void)
{
    D8(0x68)&=0xfc;P8(0x25)|=1;P8(0x3a)&=0xbf;u32 event=P8(7);P8(7)=event;P8(0x17)|=32;P8(0)=1;
    if(P8(0x30)&128)P8(0x39)|=128;else P8(0x39)&=0x7f;
    u32 hi=P8(0x37),lo=P8(0x36);D16(0x70)=(hi<<8)|lo;
    u32 type=P8(0x30)&0x60,result=1;
    if(type==0)result=native_usb_standard_request();else if(type==0x20)result=native_usb_class_request();else if(type==0x40)result=native_usb_vendor_request();
    u32 state;
    if(result){ep0_stall();state=8;}
    else if(!D16(0x70))state=6;
    else if(P8(0x39)&128)state=1;
    else{P8(0x3b)&=0xfd;state=4;}
    D8(0x31)=state;
}
FN(native_usb_ep0_in_start) void native_usb_ep0_in_start(void)
{
    u32 flags=D8(0x68);
    if(flags&16){
        D8(0x68)=flags&0xef;P8(0x17)&=0xdf;
        P8(0x88)=D32(0x6c)>>8;P8(0x89)=D8(0x6c);P8(0x8a)=D16(0x74)>>8;P8(0x8b)=D8(0x74);P8(0x39)|=1;
    }else if(D16(0x74)>=D8(0x181)){
        P8(0x81)=0;P8(0x82)|=2;u32 n=D8(0x181);
        while(n--){u32 ptr=D32(0x6c);u32 byte=B8(ptr++);P8(0x83)=byte;D32(0x6c)=ptr;}
        P8(0x82)&=0xfd;u32 max=D8(0x181);D16(0x74)=D16(0x74)-max;
    }else{
        P8(0x81)=0;P8(0x82)|=2;u32 n=D16(0x74);
        while(n--){u32 ptr=D32(0x6c);u32 byte=B8(ptr++);P8(0x83)=byte;D32(0x6c)=ptr;}
        P8(0x82)&=0xfd;D16(0x74)=0;P8(0x3a)|=64;
    }
    D8(0x31)=2;D8(0x17c)=0;P8(0x3a)&=0xfd;
}
FN(native_usb_ep0_in_wait) void native_usb_ep0_in_wait(void)
{
    u32 event=D8(0x17c);
    if(event==4){
        D8(0x17c)=0;D8(0x76)=0;
        if(D16(0x74)){D8(0x31)=1;return;}
        u32 host=D16(0x70),total=D16(0x72);if(host==total){D8(0x31)=6;return;}
        u32 len=D16(0x72),mask=(u32)D8(0x181)-1;if(len&mask){D8(0x31)=6;return;}
        P8(0x3a)|=64;return;
    }
    if(event==6){D8(0x17c)=0;if(P8(0x3a)&1)native_usb_backend_diagnostic(7);return;}
    if(D8(0x17c)==7){
        u32 hi=P8(0x8a),lo=P8(0x8b);D16(0x74)=(hi<<8)|lo;D8(0x76)=0;P8(0x25)|=1;
        u32 rem=D16(0x74),host=D16(0x70);if(rem==host){ep0_stall();D8(0x31)=8;}else D8(0x31)=6;return;
    }
    if(D8(0x68)&1){D8(0x31)=0;return;}
    if(!(P8(7)&4))return;P8(7)=4;D8(0x76)=D8(0x76)+1;
    if(D8(0x76)<=2)return;D8(0x76)=0;D16(0x74)=0;P8(0x25)|=1;D8(0x31)=6;
}
FN(native_usb_ep0_out_wait) void native_usb_ep0_out_wait(void)
{
    u32 event=D8(0x17c);
    if(event==1){D8(0x17c)=0;D8(0x76)=0;D8(0x31)=4;return;}
    if(event==3){if(P8(0x3b)&1)native_usb_backend_diagnostic(8);return;}
    if(D8(0x68)&1){D8(0x31)=0;return;}
    if(!(P8(7)&8))return;P8(7)=8;D8(0x76)=D8(0x76)+1;
    if(D8(0x76)<=2)return;D8(0x76)=0;D16(0x74)=0;P8(0x25)|=1;D8(0x31)=6;
}
FN(native_usb_ep0_out_read) void native_usb_ep0_out_read(void)
{
    D8(0x17c)=0;P8(0x80)=0;u32 hi=P8(0x84),lo=P8(0x85),n=(hi<<8)|lo;
    if(!n){u32 rem=D16(0x74);if(!rem)D8(0x31)=6;else if(D16(0x72)==rem)D8(0x31)=3;else D8(0x31)=5;return;}
    if(D16(0x74)<n){ep0_stall();D8(0x31)=8;return;}
    P8(0x80)=0;P8(0x82)|=1;
    for(u32 i=0;i<n;i++){u32 ptr=D32(0x6c);u32 byte=P8(0x83);B8(ptr)=byte;D32(0x6c)=D32(0x6c)+1;}
    P8(0x82)&=0xfe;u16 rem=D16(0x74)-n;D16(0x74)=rem;
    if(rem){P8(0x3b)&=0xfd;D8(0x31)=3;}else D8(0x31)=5;
}
FN(native_usb_ep0_commit_out) void native_usb_ep0_commit_out(void)
{
    u32 request=P8(0x31);
    if(request==0){native_usb_ep0_command();return;}
    if(request==6&&!D16(0x74)){D8(0x31)=6;return;}
    ep0_stall();D8(0x31)=8;
}
FN(native_usb_ep0_command) void native_usb_ep0_command(void)
{
    if(D8(0x36)==1){
        if(D8(0x7c)==0x1d&&D8(0x7d)==4){ep0_stall();D8(0x31)=8;return;}
        D8(0x36)=0;D8(0x34)=2;
    }else if(D8(0x36)==2){D8(0x36)=0;D8(0x34)=2;}
    for(u32 i=0;i<=11;i++)D8(0x1bc+i)=D8(0x7c+i);
    D8(0x38)|=1;D8(0x31)=6;if(D8(0x4c)==1){P8(0x40)&=0xfe;P8(0x41)&=0xfe;}
}
FN(native_usb_ep0_status_start) void native_usb_ep0_status_start(void)
{
    u32 value=P8(7);P8(7)=value;
    if(P8(0x39)&128){P8(0x39)&=0x7f;P8(0x3b)&=0xfd;}
    else{
        u32 flags=D8(0x68);if(flags&4){D8(0x68)=flags&0xfb;P8(0x38)|=128;}
        P8(0x39)|=128;P8(0x3a)&=0xfd;P8(0x3a)|=64;
    }
    D8(0x17c)=0;D8(0x31)=7;
}
FN(native_usb_ep0_status_wait) void native_usb_ep0_status_wait(void)
{
    u32 event=D8(0x17c);
    if(event==4||event==1){
        D8(0x17c)=0;D8(0x76)=0;P8(0x80)=0;u32 hi=P8(0x84),lo=P8(0x85);
        if((hi<<8)|lo){ep0_stall();D8(0x31)=8;return;}
        u32 flags=D8(0x68);if(flags&8){D8(0x68)=flags&0xf7;native_usb_test_mode();}D8(0x31)=8;return;
    }
    if(event==6||event==3){D8(0x17c)=0;if(P8(0x3b)&1)native_usb_backend_diagnostic(10);return;}
    if(D8(0x68)&1){D8(0x31)=0;return;}
    if(P8(0x39)&128){
        if(!(P8(7)&4))return;D8(0x76)=0;P8(0x39)&=0x7f;
        if(D16(0x70)&&!D16(0x74)){P8(0x3b)&=0xfd;D8(0x31)=4;}
        else{ep0_stall();D8(0x31)=8;}
    }else{
        if(!(P8(7)&8))return;D8(0x76)=0;P8(0x39)|=128;
        if(D16(0x74)){ep0_stall();D8(0x31)=8;}
        else{P8(0x3a)&=0xfd;P8(0x3a)|=64;D8(0x31)=2;}
    }
}
FN(native_usb_test_mode) __attribute__((noreturn)) void native_usb_test_mode(void)
{
    P8(0x10)=0;P8(0x11)=0;P8(0x12)=0;P8(0x13)=0;P8(0x14)=0;
    if((P8(0x24)&4)||(P8(0x24)&2))P8(0x23)=(P8(0x23)&0xfc)|2;
    P8(0x21)&=0xbf;P8(0x21)|=128;P8(0x24)|=128;while(native_usb_vbus()){}
    P8(0x24)&=0x7f;P8(0x23)=(P8(0x23)&0xfc)|1;P8(0x23)&=0x7f;P8(0x21)&=0xfe;for(;;){}
}
FN(native_usb_ep0_step) void native_usb_ep0_step(void)
{
    switch(D8(0x31)){
        case 0:native_usb_ep0_setup();return;case 1:native_usb_ep0_in_start();return;case 2:native_usb_ep0_in_wait();return;
        case 3:native_usb_ep0_out_wait();return;case 4:native_usb_ep0_out_read();return;case 5:native_usb_ep0_commit_out();return;
        case 6:native_usb_ep0_status_start();return;case 7:native_usb_ep0_status_wait();return;
        default:native_usb_backend_diagnostic(6);return;
    }
}
