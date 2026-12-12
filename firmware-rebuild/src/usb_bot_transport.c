#include "usb_transport_abi.h"
FN(native_usb_bot_init)
void native_usb_bot_init(void)
{
    BOT.io_flags&=0x3e;D8(0x38)&=0xfc;BOT.sector_bytes=512;BOT.lba=0;BOT.page_bytes=0;
    BOT.data_pointer=0;BOT.page_pointer=0;BOT.mask_pointer=0;BOT.host_bytes=0;BOT.device_bytes=0;BOT.transfer_bytes=0;BOT.ready_count=0;
    for(unsigned i=0;i<12;++i)D8(0x1bc+i)=0;
    for(unsigned i=0;i<2048;++i)BOT.data[i]=0;
    D8(0x1ac)=0x55;D8(0x1ad)=0x53;D8(0x1ae)=0x42;D8(0x1af)=0x53;
    D8(0x1c8)=0;D8(0x1c9)=0;D8(0x1ca)=0;BOT.media_flags|=1;
}
FN(native_usb_prepare_csw)
void native_usb_prepare_csw(void)
{
    D8(0x1b0)=D8(0x190);D8(0x1b1)=D8(0x191);D8(0x1b2)=D8(0x192);D8(0x1b3)=D8(0x193);
    u32 residue=0;if(D8(0x4c)!=2)residue=BOT.host_bytes-BOT.device_bytes;
    D8(0x1b4)=residue;D8(0x1b5)=residue>>8;D8(0x1b6)=residue>>16;D8(0x1b7)=residue>>24;
    D8(0x1b8)=D8(0x4c);BOT.io_flags&=0x7f;BOT.transfer_bytes=13;BOT.device_bytes=BOT.host_bytes;
    BOT.data_pointer=(u32)&native_usb_device_ram[0x1ac];D8(0x32)=0;
}
FN(native_usb_setup_dma)
void native_usb_setup_dma(void)
{
    u32 p=D32(0x0c);B8(p+0x825c)&=0xfe;
    p=D32(0x0c);B8(p+0x299)=(B8(p+0x299)&15)|16;
    p=D32(0x0c);B8(p+0x825e)|=1;
    p=D32(0x0c);B8(p+0x8253)|=0x80;
    p=D32(0x0c);B8(p+0x825b)&=0x3f;
    if(BOT.io_flags&0x40){
        p=D32(0x0c);u32 address=BOT.dma_buffer&0x0fffffffu;
        B32(p+0x8254)=(B32(p+0x8254)&0xf0000000u)|address;
        B32(p+0x8258)=(B32(p+0x8258)&0xf0000000u)|0x100000;
        B8(p+0x8257)|=0x30;
        p=D32(0x0c);B8(p+0x825b)&=0xcf;
    }else{
        p=D32(0x0c);B32(p+0x8254)=(B32(p+0x8254)&0xf0000000u)|0x100000;
        u32 address=BOT.dma_buffer&0x0fffffffu;
        B32(p+0x8258)=(B32(p+0x8258)&0xf0000000u)|address;
        B8(p+0x8257)&=0xcf;
        p=D32(0x0c);B8(p+0x825b)|=0x30;
    }
    p=D32(0x0c);B8(p+0x8257)&=0xbf;
    p=D32(0x0c);u32 count=BOT.transfer_bytes&0xffffff;
    B32(p+0x8250)=(B32(p+0x8250)&0xff000000u)|count;B8(p+0x264)|=0x70;
    p=D32(0x0c);B8(p+0x281)|=8;
    p=D32(0x0c);B8(p+0x271)&=0xf7;
    p=D32(0x0c);B8(p+0x825c)|=1;
}
FN(native_usb_stop_dma)
void native_usb_stop_dma(void){u32 p=D32(0x0c);B8(p+0x825c)&=0xfe;}
FN(native_usb_bot_wait_cbw)
void native_usb_bot_wait_cbw(void)
{
    u8 command=D8(0x38);
    if(command&1){D8(0x38)=command&0xfe;native_usb_trace_noop(4);D8(0x35)=1;return;}
    if(D8(0x69))return;command=D8(0x38);
    if(command&2){
        u8 flags=BOT.io_flags;if(!(flags&1))return;
        D8(0x38)=command&0xfd;BOT.io_flags=flags&0xfe;native_usb_decode_cbw();
    }else{
        D8(0x38)|=2;BOT.io_flags&=0x7f;BOT.transfer_bytes=31;BOT.data_pointer=(u32)&native_usb_device_ram[0x18c];D8(0x33)=0;
    }
}
FN(native_usb_bot_dispatch)
void native_usb_bot_dispatch(void)
{
    if(D8(0x1bc)!=0)BOT.ready_count=0;
    u32 result;
    switch(D8(0x1bc)){
    case 0:result=native_usb_test_ready();break;
    case 3:result=native_usb_request_sense();break;
    case 0x12:result=native_usb_inquiry();break;
    case 0x1b:result=native_usb_start_stop();break;
    case 0x1d:result=native_usb_send_diagnostic();break;
    case 0x1e:result=native_usb_prevent_allow();break;
    case 0x23:result=native_usb_read_format_capacities();break;
    case 0x25:B8(0x23918ec)=1;result=native_usb_read_capacity();break;
    case 0x28:result=native_usb_read10();break;
    case 0x2a:result=native_usb_write10();break;
    case 0x2b:result=native_usb_seek10();break;
    case 0x2f:result=native_usb_verify10();break;
    case 0x55:result=native_usb_mode_select();break;
    case 0x5a:result=native_usb_mode_sense();break;
    default:result=native_usb_unknown_command();break;
    }
    if(result==1){
        if(!BOT.device_bytes)goto finished;
        D8(0x36)=1;BOT.transfer_bytes=BOT.device_bytes;
        if(BOT.io_flags&0x80)native_usb_setup_dma();
        if(BOT.io_flags&0x40)D8(0x32)=0;else D8(0x33)=0;
    }else{
        if(!BOT.host_bytes)goto finished;
        BOT.device_bytes=0;D8(0x36)=1;
        if(BOT.io_flags&0x40){P8(0x40)|=1;D8(0x32)=3;}
        else{
            P8(0x41)|=2;native_usb_tick_reset();while(native_usb_tick_expired(1)!=1){}native_usb_tick_finish();
            P8(0x80)|=2;u32 count=(u32)P8(0x84)<<8;count|=P8(0x85);P8(0x80)&=0xfd;
            if(BOT.host_bytes<=count){P8(0x26)|=2;goto finished;}
            P8(0x41)|=1;D8(0x33)=3;
        }
    }
    D8(0x35)=2;return;
finished:
    D8(0x36)=2;BOT.io_flags|=1;D8(0x35)=2;
}
FN(native_usb_bot_wait_data)
void native_usb_bot_wait_data(void)
{
    u8 flags=BOT.io_flags;if(!(flags&1)||D8(0x36)!=2)return;BOT.io_flags=flags&0xfe;P8(0x41)|=2;
    if(D8(0x1bc)==0x55)native_usb_commit_mode_select();
    if(!D8(0x69)){native_usb_prepare_csw();D8(0x35)=3;native_usb_trace_noop(5);}
    else{D8(0x34)=0;D8(0x35)=0;}
}
FN(native_usb_bot_wait_csw)
void native_usb_bot_wait_csw(void)
{u8 flags=BOT.io_flags;if(flags&1){BOT.io_flags=flags&0xfe;D8(0x35)=0;native_usb_trace_noop(5);}}
FN(native_usb_bot_step)
void native_usb_bot_step(void)
{
    if(D8(0x54)!=2)return;
    switch(D8(0x35)){
    case 0:native_usb_bot_wait_cbw();break;case 1:native_usb_bot_dispatch();break;
    case 2:native_usb_bot_wait_data();break;case 3:native_usb_bot_wait_csw();break;
    default:native_usb_backend_diagnostic(5);break;
    }
}
