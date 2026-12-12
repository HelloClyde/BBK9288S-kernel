#include "usb_control_abi.h"
FN(native_usb_soc_hook) void native_usb_soc_hook(void){}
FN(native_usb_init_hook) void native_usb_init_hook(void){}
FN(native_usb_soc_init) void native_usb_soc_init(void)
{
    B8(0x300f35)&=0x7f;B8(0x300f2f)=0x96;B8(0x300f20)=0x17;
    B8(0x402a3)=6;B8(0x402a9)=255;B8(0x402a6)|=64;native_usb_soc_hook();
    B8(D32(0xc)+0x2c0)&=0xef;B8(D32(0xc)+0x2df)&=0x7f;
    B8(D32(0xc)+0x264)|=0x70;B8(D32(0xc)+0x271)&=0xf7;B8(D32(0xc)+0x281)|=8;
}
FN(native_usb_vbus) u32 native_usb_vbus(void){return P8(0x22)>>7;}
FN(native_usb_device_state_init) void native_usb_device_state_init(void)
{
    D8(0x54)=0;D8(0x69)=0;D8(0x180)=0;D8(0x68)=0;D8(0x3c)=0;
    D8(0x76)=0;D8(0x77)=0;D8(0x78)=0;D8(0x79)=0;D8(0x188)=0;
    D32(0x6c)=0;D16(0x74)=0;D16(0x72)=0;D16(0x70)=0;
    D16(0x186)=0;D16(0x184)=0;D16(0x182)=0;D8(0x181)=0;
    D8(0x17d)=0;D8(0x17c)=0;D8(0x17f)=0;D8(0x17e)=0;
    for(u32 i=0;i<=255;i++)D8(0x7c+i)=0;
}
FN(native_usb_storage_state_init) void native_usb_storage_state_init(void)
{native_memset((u32)native_usb_storage_state,0,2);native_memset((u32)(native_usb_storage_state+4),0,12);D32(8)=0;}
FN(native_usb_software_reset) void native_usb_software_reset(void)
{
    for(u32 i=0x10;i<=0x30;i+=4)D8(i)=0;
    D8(0x3e)=0;D8(0x3d)=0;D8(0x4c)=0;D8(0x38)=0;D32(0x44)=0;D32(0x40)=0;D32(0x48)=0;
    D8(0x31)=8;D8(0x32)=2;D8(0x33)=2;D8(0x34)=2;D8(0x35)=0;D8(0x36)=0;
    B32(0x2319600)=0;B32(0x2319604)=0;native_usb_device_state_init();native_usb_bot_init();
}
FN(native_usb_register_test) u32 native_usb_register_test(u32 repeat)
{
    u32 reg_error,fifo_error;
    do{
        P8(0x25)|=32;P8(0x92)|=2;while(P8(0x92)&128){}
        reg_error=1;fifo_error=1;
        P8(0x18)=127;if(P8(0x18)!=127)goto done;
        P8(0x18)=0x55;if(P8(0x18)!=0x55)goto done;
        P8(0x18)=0x2a;if(P8(0x18)!=0x2a)goto done;
        P8(0x18)=0;if(P8(0x18)!=0)goto done;
        P8(0x38)=127;if(P8(0x38)!=127)goto done;
        P8(0x38)=0x55;if(P8(0x38)!=0x55)goto done;
        P8(0x38)=0x2a;if(P8(0x38)!=0x2a)goto done;
        P8(0x38)=0;if(P8(0x38)!=0)goto done;
        P8(0x9c)=255;if(P8(0x9c)!=255)goto done;
        P8(0x9c)=0x55;if(P8(0x9c)!=0x55)goto done;
        P8(0x9c)=0xaa;if(P8(0x9c)!=0xaa)goto done;
        P8(0x9c)=0;if(P8(0x9c)!=0)goto done;
        P8(0x97)=15;if(P8(0x97)!=15)goto done;
        P8(0x97)=5;if(P8(0x97)!=5)goto done;
        P8(0x97)=10;if(P8(0x97)!=10)goto done;
        P8(0x97)=0;if(P8(0x97)!=0)goto done;
        P8(0x51)=255;if(P8(0x51)!=255)goto done;
        P8(0x51)=0x55;if(P8(0x51)!=0x55)goto done;
        P8(0x51)=0xaa;if(P8(0x51)!=0xaa)goto done;
        P8(0x51)=0;if(P8(0x51)!=0)goto done;
        reg_error=0;P8(0x3f)=8;P8(0x25)|=32;P8(0x80)=0;P8(0x81)=0;P8(0x82)|=2;
        P8(0x83)=0;P8(0x83)=255;P8(0x83)=0x55;P8(0x83)=0xaa;P8(0x82)&=0xfd;
        {u32 hi=P8(0x84),lo=P8(0x85);if(((hi<<8)|lo)!=4)goto done;}
        {u32 hi=P8(0x84),lo=P8(0x85);if(((hi<<8)|lo)!=4)goto done;}
        P8(0x82)|=1;if(P8(0x83)!=0)goto done;if(P8(0x83)!=255)goto done;
        if(P8(0x83)!=0x55)goto done;if(P8(0x83)!=0xaa)goto done;P8(0x82)&=0xfe;
        {u32 hi=P8(0x84),lo=P8(0x85);fifo_error=((hi<<8)|lo)!=0;}
done:
        if(reg_error)B32(0x2319600)=B32(0x2319600)+1;
        if(fifo_error)B32(0x2319604)=B32(0x2319604)+1;
    }while(repeat);
    return reg_error||fifo_error;
}
FN(native_usb_descriptor_init) void native_usb_descriptor_init(void)
{
    P8(0x88)=0;P8(0x89)=64;
    {u32 hi=P8(0x88),lo=P8(0x89);D16(0x56)=(hi<<8)|lo;}
    u32 n=native_usb_device_descriptor[0];for(u16 i=0;i<n;i++)P8(0x8f)=native_usb_device_descriptor[i];
    {u32 hi=P8(0x88),lo=P8(0x89);D16(0x58)=(hi<<8)|lo;}
    n=native_usb_config_descriptor[0];for(u16 i=0;i<n;i++)P8(0x8f)=native_usb_config_descriptor[i];
    for(u16 alt=0;alt<=0;alt++){
        const u8 *p=native_usb_alternate_descriptors+alt*16;n=native_usb_alternate_descriptors[0];
        for(u16 i=0;i<n;i++)P8(0x8f)=p[i];
        for(u16 ep=0;ep<p[4];ep++){
            const u8 *e=(const u8*)(descriptor_pointer(alt)+ep*8);n=e[0];
            for(u16 i=0;i<n;i++)P8(0x8f)=e[i];
        }
    }
    for(u16 string=0;string<=3;string++){
        u32 hi=P8(0x88),lo=P8(0x89);D16(0x5c+string*2)=(hi<<8)|lo;
        const u8 *p=(const u8*)native_usb_string_pointers[string];n=p[0];
        for(u16 i=0;i<n;i++)P8(0x8f)=p[i];
    }
}
FN(native_usb_hardware_init) void native_usb_hardware_init(void)
{
    if(native_usb_register_test(0)==1)native_usb_backend_diagnostic(2);
    P8(7)=255;P8(8)=255;P8(9)=255;P8(10)=255;P8(2)=255;P8(3)=255;P8(4)=255;P8(1)=255;P8(0)=255;
    P8(0x10)|=128;P8(0x10)|=64;P8(0x10)|=32;P8(0x10)|=16;P8(0x10)|=2;
    P8(0x11)|=128;P8(0x11)|=1;P8(0x12)|=1;P8(0x12)|=2;P8(0x12)|=4;
    P8(0x14)|=2;P8(0x14)|=1;P8(0x14)|=128;P8(0x21)=0;P8(0x23)=1;P8(0x24)=0;
    P8(0x94)&=0xf7;P8(0x94)|=4;P8(0x94)|=2;P8(0x94)|=128;P8(0x95)|=8;P8(0x95)|=1;
    native_usb_descriptor_init();
    P8(0x70)=2;P8(0x71)=0;P8(0x72)=2;P8(0x73)=128;
    for(u32 p=0x74;p<=0x7e;p+=2){P8(p)=3;P8(p+1)=0;}
}
FN(native_usb_controller_init) void native_usb_controller_init(void)
{
    native_usb_trace_noop(0);native_usb_storage_state_init();native_usb_software_reset();native_usb_hardware_init();native_usb_trace_noop(1);
    D8(0x3c)|=1;P8(0x23)=(P8(0x23)&0xfc)|1;P8(0x23)&=0x7f;P8(0x21)&=0xbf;P8(0x21)&=0xfe;
    B8(0x300f2f)=0x96;B8(0x300f20)=0x37;for(volatile u32 i=0;i<=15;i++){}
    B8(0x300f2f)=0x96;B8(0x300f20)=0x27;D8(0x3c)=(D8(0x3c)&0xfd)|1;
}
FN(native_usb_init) void native_usb_init(void)
{D32(0xc)=0x40000;native_usb_soc_init();native_usb_controller_init();D32(0x50)=0;native_usb_init_hook();}
FN(native_usb_detach) void native_usb_detach(void)
{
    native_usb_trace_noop(1);P8(0x23)=(P8(0x23)&0xfc)|1;P8(0x23)&=0x7f;P8(0x21)&=0xbf;P8(0x21)&=0xfe;
    D8(0x3c)=(D8(0x3c)&0xfd)|1;
}
