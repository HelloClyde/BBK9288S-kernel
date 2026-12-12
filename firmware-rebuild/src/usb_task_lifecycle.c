#include "usb_task_abi.h"
FN(native_usb_line_state) u32 native_usb_line_state(void){return P8(0x22)&3;}
FN(native_usb_attach_line) void native_usb_attach_line(void)
{
    if(native_usb_storage_state[1])return;
    B8(0x300f2f)=0x96;B8(0x300f20)=0x17;P8(0x21)|=1;P8(0x21)|=128;P8(0x23)|=128;P8(0x23)=(P8(0x23)&0xfc)|2;
    u32 attempts=0;
    while(attempts<=9999){if((u8)native_usb_line_state()==1)break;attempts++;}
    if(attempts>9999)native_usb_attach_timeout=1;
    if(!native_usb_attach_timeout){native_usb_storage_state[0]=0x70;D32(0x50)=1;native_usb_storage_state[1]=1;}
}
FN(native_usb_disconnect_line) void native_usb_disconnect_line(void)
{
    if(native_usb_storage_state[1])return;
    native_usb_storage_state[0]=0x71;D32(8)=0;D32(0x50)=0;
    B8(0x300f2f)=0x96;B8(0x300f20)=0x37;for(volatile u32 i=0;i<=15;i++){}
    B8(0x300f2f)=0x96;B8(0x300f20)=0x27;native_usb_storage_state[1]=1;
}
FN(native_usb_connect) void native_usb_connect(void)
{
    P8(0x21)|=1;P8(0x21)|=128;P8(0x23)|=128;P8(0x23)=(P8(0x23)&0xfc)|2;
    u32 attempts=0;
    while(attempts<=999){if((u8)native_usb_line_state()==1)break;attempts++;}
    if(attempts>999)native_usb_attach_timeout=1;
    P8(0x11)|=32;P8(0x11)|=16;P8(0x21)|=64;D8(0x3c)&=0xfe;
}
FN(native_usb_bus_reset) void native_usb_bus_reset(void)
{
    D8(0x3c)&=0xfb;native_usb_trace_noop(1);P8(0x23)&=0xfc;
    if(!(D8(0x68)&2)){
        P8(0x3b)|=128;P8(0x39)&=0xfe;P8(0x17)|=32;P8(0x17)|=16;P8(0x17)|=2;P8(0x17)|=1;
        P8(0x52)&=0xdf;P8(0x56)&=0xdf;P8(0x5a)&=0xdf;P8(0)=1;
        D8(0x10)=0;D8(0x14)&=0x84;D8(0x18)=0;D8(0x1c)=0;D8(0x20)=0;D8(0x24)=0;D8(0x28)=0;D8(0x2c)=0;D8(0x30)=0;
        D8(0x31)=8;D8(0x32)=2;D8(0x33)=2;D8(0x34)=2;D8(0x35)=0;
        native_usb_device_state_init();native_usb_bot_init();D8(0x36)=0;
        u32 maximum=native_usb_device_descriptor[7];D8(0x181)=maximum;P8(0x3f)=maximum;P8(0x25)|=32;D8(0x68)|=2;
    }native_usb_trace_noop(2);
}
FN(native_usb_bus_events) void native_usb_bus_events(void)
{if(D8(0x3c)){if(D8(0x3c)&4)native_usb_bus_reset();if(D8(0x3c)&8)native_usb_suspend();}}
FN(native_usb_poll_endpoints) void native_usb_poll_endpoints(void)
{
    if(D8(0x68)&1){if(D8(0x31)==8)D8(0x31)=0;}
    if(D8(0x32)<=1)native_usb_bulk_in();if(D8(0x33)<=1)native_usb_bulk_out();if(D8(0x34)<=1)native_usb_cbi_step();
    if(D8(0x31)!=8)native_usb_ep0_step();
}
FN(native_usb_suspend) void native_usb_suspend(void)
{
    D8(0x3c)&=0xf7;P8(1)=64;P8(0x11)|=64;
    for(;;){
        u32 flags=D8(0x68);
        if(flags&64){
            D8(0x68)=flags&0xbf;P8(0x11)&=0xbf;native_usb_tick_reset();P8(0x21)|=8;
            while(native_usb_tick_expired(1)!=1){}native_usb_tick_finish();P8(0x21)&=0xf7;
            native_usb_ie_clear();D8(0x14)|=64;native_usb_ie_set();
        }
        if(D8(0x14)&128){
            u32 vbus=native_usb_vbus();native_usb_ie_clear();vbus=(u8)vbus;D8(0x14)&=0x7f;native_usb_ie_set();
            if(!vbus){P8(0x21)&=0xdf;P8(0x11)&=0xbf;native_usb_detach();return;}break;
        }
        if(D8(0x14)&64){
            u32 line=native_usb_line_state();native_usb_ie_clear();line=(u8)line;D8(0x14)&=0xbf;native_usb_ie_set();
            if(line!=1&&line!=3){P8(0x21)&=0xdf;break;}P8(0x11)|=64;
        }
        if(native_usb_application_active&&D32(8)==1&&(signed char)native_usb_volume_seen==1){
            native_usb_storage_state[5]=0;native_usb_storage_state[4]=255;native_usb_detach();D32(0x50)=0;native_usb_disconnect_line();
            native_usb_volume_seen=0;native_usb_attach_timeout=0;native_usb_storage_state[0x34]=3;native_usb_storage_state[0x35]=4;
            native_memcpy((u32)(native_usb_storage_state+0x3c),(u32)(native_usb_storage_state+0x2c),10);
            S32(0x38)=0;native_usb_system_notify(1,(volatile void*)(native_usb_storage_state+0x38));native_usb_storage_state[1]=0;native_fs_refresh_cache();
        }
        volatile u32 pattern;native_ros_twai_flg(&pattern,2,0x1111,2,-1);native_ros_clr_flg(2,0x1110);
    }
    native_ros_clr_flg(2,0x1110);
}
FN(native_usb_task) __attribute__((noreturn)) void native_usb_task(void)
{
    for(;;){
        if(native_usb_attach_timeout==1){
            B8(0x300f2f)=0x96;B8(0x300f20)=0x37;for(volatile u32 i=0;i<=15;i++){}
            B8(0x300f2f)=0x96;B8(0x300f20)=0x27;
            volatile u32 pattern;native_ros_twai_flg(&pattern,2,0x1111,2,-1);native_ros_clr_flg(2,0x1110);native_usb_attach_timeout=0;
        }
        if((u8)native_usb_vbus()==1){
            if(!D32(0x50)){native_usb_storage_state[5]=0;native_usb_storage_state[4]=255;native_usb_attach_line();}
            if(native_usb_storage_state[5]==1&&native_usb_storage_state[4]==0x70){
                u32 accepted=native_usb_storage_state[6];if(accepted==1){
                    native_usb_storage_state[5]=0;native_usb_storage_state[4]=255;BOT.last_lba=D32(0);BOT.dma_buffer=(u32)(native_usb_device_ram+0x1cc);
                    native_usb_connect();D32(8)=accepted;
                }
            }
            if(D32(8)==1){native_usb_bus_events();native_usb_poll_endpoints();native_usb_bot_step();native_usb_decode_irq_flags();}
        }else{
            u32 wait=1;
            if(D32(8)==1){native_usb_storage_state[5]=0;native_usb_storage_state[4]=255;native_usb_detach();D32(0x50)=0;native_usb_disconnect_line();wait=0;}
            if(native_usb_storage_state[5]==1){if(native_usb_storage_state[4]==0x71){native_usb_storage_state[5]=0;native_usb_storage_state[4]=255;}}
            native_usb_attach_timeout=0;
            if(wait){volatile u32 pattern;native_ros_twai_flg(&pattern,2,0x1111,2,-1);native_ros_clr_flg(2,0x1110);}
        }
        if(native_usb_storage_state[1]!=1)continue;
        u32 message=native_usb_storage_state[0];
        if(message==0x70){
            if(!native_usb_attach_timeout){int result=native_usb_system_busy();if(result)continue;
                native_usb_storage_state[0x18]=3;native_usb_storage_state[0x19]=3;
                native_memcpy((u32)(native_usb_storage_state+0x20),(u32)(native_usb_storage_state+0x10),10);
                S32(0x1c)=result;native_usb_system_notify(1,(volatile void*)(native_usb_storage_state+0x1c));
            }message=native_usb_storage_state[0];
        }
        if(message==0x71){if(native_usb_application_active){
            native_usb_attach_timeout=0;native_usb_volume_seen=0;native_usb_storage_state[0x34]=3;native_usb_storage_state[0x35]=4;
            native_memcpy((u32)(native_usb_storage_state+0x3c),(u32)(native_usb_storage_state+0x2c),10);
            S32(0x38)=0;native_usb_system_notify(1,(volatile void*)(native_usb_storage_state+0x38));native_usb_storage_state[1]=0;
        }}
    }
}
