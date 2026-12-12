#include "usb_control_abi.h"
FN(native_usb_get_status) u32 native_usb_get_status(void)
{
    if(!D8(0x54))return 1;if(!(P8(0x30)&128))return 1;
    u32 recipient=P8(0x30)&31;
    if(recipient==0){
        if(P8(0x33)||P8(0x32)||P8(0x35)||P8(0x34)||P8(0x37))return 1;
        u32 len=P8(0x36);if(len!=2)return 1;
        D8(0x7c)=((D8(0x68)>>7)<<1)+1;D8(0x7d)=0;D16(0x74)=len;D16(0x72)=len;D32(0x6c)=(u32)(native_usb_device_ram+0x7c);return 0;
    }
    if(recipient==1){
        if(D8(0x54)==1)return 1;
        if(P8(0x33)||P8(0x32)||P8(0x35)||P8(0x34)||P8(0x37))return 1;
        u32 len=P8(0x36);if(len!=2)return 1;
        D8(0x7d)=0;D8(0x7c)=0;D16(0x74)=len;D16(0x72)=len;D32(0x6c)=(u32)(native_usb_device_ram+0x7c);return 0;
    }
    if(recipient!=2)return 1;
    if(P8(0x33)||P8(0x32)||P8(0x35)||P8(0x37)||P8(0x36)!=2)return 1;
    if(P8(0x34)==0){
        u32 halt=1;if(!(P8(0x3a)&1)){if(!(P8(0x3b)&1))halt=0;}
        D8(0x7c)=halt;D8(0x7d)=0;D16(0x74)=2;D16(0x72)=2;D32(0x6c)=(u32)(native_usb_device_ram+0x7c);return 0;
    }
    if(D8(0x54)==1)return 1;
    u32 result=1,low=D8(0x7c),high=D8(0x7d),remaining=D16(0x74),total=D16(0x72),ptr=D32(0x6c);
    for(u32 i=0;i<=2;i++){
        u32 ep=P8(0x34);if(ep!=D8(0x64+i))continue;
        if(i<=2){low=(P8(0x40+i)&1)!=0;high=0;}
        remaining=2;total=2;ptr=(u32)(native_usb_device_ram+0x7c);result=0;
    }
    D32(0x6c)=ptr;D16(0x72)=total;D16(0x74)=remaining;D8(0x7d)=high;D8(0x7c)=low;return result;
}
FN(native_usb_clear_feature) u32 native_usb_clear_feature(void)
{
    if(!D8(0x54))return 1;if(P8(0x30)&128)return 1;u32 recipient=P8(0x30)&31;
    if(recipient==0){
        if(P8(0x33))return 1;
        if(P8(0x32)==1){
            if(P8(0x35)||P8(0x34)||P8(0x37)||P8(0x36))return 1;
            if(!(native_usb_config_descriptor[7]&32))return 1;D8(0x68)&=0x7f;return 0;
        }
        if(P8(0x32)==2)return 1;return 1;
    }
    if(recipient!=2)return 1;
    if(P8(0x33)||P8(0x32)||P8(0x35)||P8(0x37))return 1;
    u32 length=P8(0x36);if(length)return 1;if(!P8(0x34))return 1;if(D8(0x54)==1)return 1;
    u32 result=1,command=D8(0x36),in=D8(0x32),flags=BOT.io_flags,out=D8(0x33),cbi=D8(0x34),high=D8(0x7d),remaining=D16(0x74),total=D16(0x72),ptr=D32(0x6c);
    for(u32 i=length;i<=2;i++){
        u32 ep=P8(0x34);if(ep!=D8(0x64+i))continue;
        if(i==0){
            P8(0x40)|=4;if(P8(0x40)&1){P8(0x26)|=1;if(command!=3){P8(0x40)&=0xfe;in=2;if(command==1){command=2;flags|=1;}}}
        }else if(i==1){
            P8(0x41)|=4;if(P8(0x41)&1){P8(0x26)|=2;if(command!=3){P8(0x41)&=0xfe;out=2;if(command==1){command=2;flags|=1;}}}
        }else{
            P8(0x42)|=4;if(P8(0x42)&1){P8(0x26)|=4;if(command!=3){P8(0x42)&=0xfe;cbi=2;}}
        }
        high=0;remaining=2;total=2;ptr=(u32)(native_usb_device_ram+0x7c);result=0;
    }
    D32(0x6c)=ptr;D16(0x72)=total;D16(0x74)=remaining;D8(0x7d)=high;D8(0x34)=cbi;D8(0x33)=out;BOT.io_flags=flags;D8(0x32)=in;D8(0x36)=command;return result;
}
FN(native_usb_set_feature) u32 native_usb_set_feature(void)
{
    if(P8(0x30)&128)return 1;u32 recipient=P8(0x30)&31;
    if(recipient==0){
        if(P8(0x33))return 1;
        if(P8(0x32)==1){
            if(!D8(0x54))return 1;if(P8(0x35)||P8(0x34)||P8(0x37)||P8(0x36))return 1;
            if(!(native_usb_config_descriptor[7]&32))return 1;D8(0x68)|=128;return 0;
        }
        if(P8(0x32)==2)return 1;return 1;
    }
    if(recipient!=2)return 1;u32 state=D8(0x54);if(!state)return 1;
    if(P8(0x33)||P8(0x32)||P8(0x35)||P8(0x37))return 1;
    u32 length=P8(0x36);if(length)return 1;
    if(!P8(0x34))return 1;if(state==1)return 1;u32 result=1;
    for(u32 i=length;i<=2;i++){
        u32 ep=P8(0x34);if(ep!=D8(0x64+i))continue;
        if(!(P8(0x40+i)&1)){P8(0x40+i)|=1;D8(0x32+i)=3;}result=0;
    }return result;
}
FN(native_usb_set_address) u32 native_usb_set_address(void)
{
    if(D8(0x54)==2)return 1;if(P8(0x30)&128)return 1;if(P8(0x30)&31)return 1;
    if(P8(0x33)||P8(0x35)||P8(0x34)||P8(0x37)||P8(0x36))return 1;
    if((signed char)P8(0x32)<0)return 1;D8(0x68)|=4;return 0;
}
FN(native_usb_get_descriptor) u32 native_usb_get_descriptor(void)
{
    if(!(P8(0x30)&128))return 1;if(P8(0x30)&31)return 1;u32 type=P8(0x33),size;
    if(type==1){
        if(P8(0x32)||P8(0x35)||P8(0x34))return 1;if(!D16(0x70))return 0;
        D32(0x6c)=D16(0x56);size=native_usb_device_descriptor[0];
    }else if(type==2){
        if(P8(0x32)||P8(0x35)||P8(0x34))return 1;if(!D16(0x70))return 0;
        D32(0x6c)=D16(0x58);u32 hi=native_usb_config_descriptor[3];size=native_usb_config_descriptor[2]+(hi<<8);
    }else if(type==3){
        if(P8(0x32)>4)return 1;if(!D16(0x70))return 0;
        u32 index=P8(0x32);D32(0x6c)=D16(0x5c+index*2);index=P8(0x32);size=*(const u8*)native_usb_string_pointers[index];
    }else return 1;
    D16(0x72)=size;u32 host=D16(0x70);if(host<(u16)size)D16(0x72)=D16(0x70);
    D16(0x74)=D16(0x72);D8(0x68)|=16;return 0;
}
FN(native_usb_get_configuration) u32 native_usb_get_configuration(void)
{
    if(!(P8(0x30)&128))return 1;if(P8(0x30)&31)return 1;if(!D8(0x54))return 1;
    if(P8(0x33)||P8(0x32)||P8(0x35)||P8(0x34)||P8(0x37)||P8(0x36)!=1)return 1;
    D8(0x7c)=D8(0x54)==2;D16(0x74)=1;D16(0x72)=1;D32(0x6c)=(u32)(native_usb_device_ram+0x7c);return 0;
}
FN(native_usb_set_configuration) u32 native_usb_set_configuration(void)
{
    if(P8(0x30)&128)return 1;if(P8(0x30)&31)return 1;if(!D8(0x54))return 1;
    if(P8(0x33)||P8(0x35)||P8(0x34)||P8(0x37)||P8(0x36)||P8(0x32)>1)return 1;
    if(P8(0x32)){D8(0x54)=2;D8(0x188)=0;native_usb_configure_endpoints(0);}
    else{D8(0x54)=1;P8(0x52)&=0xdf;P8(0x56)&=0xdf;P8(0x5a)&=0xdf;}return 0;
}
FN(native_usb_get_interface) u32 native_usb_get_interface(void)
{
    if(!(P8(0x30)&128))return 1;if((P8(0x30)&31)!=1)return 1;if(D8(0x54)!=2)return 1;
    if(P8(0x33)||P8(0x32)||P8(0x35)||P8(0x37)||P8(0x36)!=1)return 1;
    u32 index=P8(0x34);if(index)return 1;D8(0x7c)=D8(0x188);D16(0x74)=1;D16(0x72)=1;D32(0x6c)=(u32)(native_usb_device_ram+0x7c);return index;
}
FN(native_usb_set_interface) u32 native_usb_set_interface(void)
{
    if(P8(0x30)&128)return 1;if((P8(0x30)&31)!=1)return 1;if(D8(0x54)!=2)return 1;
    if(P8(0x33)||P8(0x35)||P8(0x37)||P8(0x36)||P8(0x34))return 1;
    u32 alt=P8(0x32);if(alt)return 1;D8(0x188)=P8(0x32);u32 reread=P8(0x32);native_usb_configure_endpoints((u8)reread);return alt;
}
FN(native_usb_reject_request) u32 native_usb_reject_request(void){return 1;}
FN(native_usb_standard_request) u32 native_usb_standard_request(void)
{
    if(P8(0x31)>12)return native_usb_reject_request();
    switch(P8(0x31)){
        case 0:return native_usb_get_status();case 1:return native_usb_clear_feature();case 3:return native_usb_set_feature();
        case 5:return native_usb_set_address();case 6:return native_usb_get_descriptor();case 8:return native_usb_get_configuration();
        case 9:return native_usb_set_configuration();case 10:return native_usb_get_interface();case 11:return native_usb_set_interface();
        default:return native_usb_reject_request();
    }
}
FN(native_usb_vendor_out) u32 native_usb_vendor_out(void)
{
    if(P8(0x30)&128)return 1;if(P8(0x30)&31)return 1;if(D8(0x54)!=2)return 1;
    if(P8(0x33)||P8(0x32)||P8(0x35)||P8(0x34))return 1;
    if(P8(0x37)>1)return 1;if(P8(0x37)==1&&P8(0x36))return 1;
    u32 hi=P8(0x37),lo=P8(0x36);D16(0x72)=(hi<<8)|lo;D16(0x74)=(hi<<8)|lo;D32(0x6c)=(u32)(native_usb_device_ram+0x7c);return 0;
}
FN(native_usb_vendor_in) u32 native_usb_vendor_in(void)
{
    if(!(P8(0x30)&128))return 1;if(P8(0x30)&31)return 1;if(D8(0x54)!=2)return 1;
    if(P8(0x33)||P8(0x32)||P8(0x35)||P8(0x34))return 1;
    if(P8(0x37)>1)return 1;if(P8(0x37)==1&&P8(0x36))return 1;
    u32 hi=P8(0x37),lo=P8(0x36);D16(0x72)=(hi<<8)|lo;D16(0x74)=(hi<<8)|lo;D32(0x6c)=(u32)(native_usb_device_ram+0x7c);return 0;
}
FN(native_usb_vendor_request) u32 native_usb_vendor_request(void)
{u32 req=P8(0x31);if(req==6)return native_usb_vendor_out();if(req==7)return native_usb_vendor_in();return 1;}
