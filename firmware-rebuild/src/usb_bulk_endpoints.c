/* Packet policy, byte streaming, completion and block commit remain C.
 * Volatile port transactions retain stock read/ACK/RMW/write ordering. */
#include "usb_transport_abi.h"
static void count_to_dma_ports(void)
{u32 count=BOT.transfer_bytes;P8(0x9c)=count>>24;P8(0x9d)=count>>16;P8(0x9e)=count>>8;P8(0x9f)=(u8)BOT.transfer_bytes;}
static void send_bytes(u32 count)
{
    if((int)count<=0)return;
    do{u32 p=BOT.data_pointer;u8 byte=B8(p);++p;P8(0x83)=byte;BOT.data_pointer=p;}while((int)--count>0);
}
FN(native_usb_bulk_in_start)
void native_usb_bulk_in_start(void)
{
    u8 value=P8(9);P8(9)=value;value=P8(10);P8(10)=value;
    if(BOT.io_flags&0x80){
        P8(0x91)&=0xfd;P8(0x91)|=1;P8(0x26)|=1;P8(0x40)&=0xfd;
        if(((u32)D16(0x182)-1)&BOT.transfer_bytes)P8(0x90)|=0x40;
        count_to_dma_ports();P8(0x92)|=1;BOT.transfer_bytes=0;
    }else{
        value=P8(8);P8(8)=value;P8(0x18)|=0x20;P8(0x90)&=0xbf;P8(0x40)|=2;
        if(BOT.transfer_bytes>=D16(0x182)){
            P8(0x81)|=1;P8(0x82)|=2;send_bytes(D16(0x182));P8(0x82)&=0xfd;P8(0x81)&=0xfe;
            BOT.transfer_bytes-=D16(0x182);
        }else{
            P8(0x81)|=1;P8(0x82)|=2;send_bytes(BOT.transfer_bytes);P8(0x82)&=0xfd;P8(0x81)&=0xfe;
            BOT.transfer_bytes=0;P8(0x40)|=0x40;
        }
        P8(0x40)&=0xfd;
    }
    D8(0x32)=1;D8(0x17d)=0;
}
FN(native_usb_bulk_in_wait)
void native_usb_bulk_in_wait(void)
{
    u8 event=D8(0x17d);
    if(event==7){D8(0x17d)=0;D8(0x77)=0;D8(0x36)=2;D8(0x32)=2;BOT.io_flags|=1;return;}
    if(event==4){
        D8(0x17d)=0;D8(0x77)=0;P8(0x18)&=0xdf;
        if(BOT.transfer_bytes){D8(0x32)=0;return;}
        D8(0x36)=2;D8(0x32)=2;BOT.io_flags|=1;
        if(!D8(0x69)&&BOT.host_bytes!=BOT.device_bytes){P8(0x40)|=1;D8(0x36)=1;D8(0x32)=3;}return;
    }
    if(event==6){D8(0x17d)=0;if(P8(0x40)&1)native_usb_backend_diagnostic(14);return;}
    if(!D8(0x69)){
        if(!(P8(9)&4))return;P8(9)=4;D8(0x77)=(u8)(D8(0x77)+1);
        if(D8(0x77)<=2)return;D8(0x17d)=0;D8(0x77)=0;P8(0x25)|=0x40;D8(0x36)=3;D8(0x32)=3;D8(0x33)=3;
    }else{
        if(!(P8(9)&4)&&!(P8(10)&8))return;P8(9)=4;P8(10)=8;
        /* Stock legacy-interface IN path tests retry without incrementing it. */
        if(D8(0x77)<=2)return;D8(0x17d)=0;D8(0x77)=0;P8(0x40)|=1;P8(0x41)|=1;
        D8(0x36)=2;D8(0x4c)=2;D8(0x32)=3;D8(0x33)=3;D8(0x34)=0;
    }
}
FN(native_usb_bulk_in)
void native_usb_bulk_in(void)
{switch(D8(0x32)){case 0:native_usb_bulk_in_start();break;case 1:native_usb_bulk_in_wait();break;default:native_usb_backend_diagnostic(13);break;}}
FN(native_usb_bulk_out_start)
void native_usb_bulk_out_start(void)
{
    D8(0x17e)=0;u8 value=P8(8);P8(8)=value;value=P8(10);P8(10)=value;
    if(BOT.io_flags&0x80){
        P8(0x91)&=0xfe;P8(0x91)|=2;P8(0x26)|=2;P8(0x41)&=0xfd;count_to_dma_ports();P8(0x92)|=1;BOT.transfer_bytes=0;D8(0x33)=1;return;
    }
    P8(0x80)|=2;value=P8(0x22);(void)value;u32 count=(u32)P8(0x84)<<8;count|=P8(0x85);P8(0x80)&=0xfd;
    if(!count){
        if(!BOT.transfer_bytes)goto finished;
        P8(0x19)|=0x10;P8(0x41)&=0xfd;D8(0x33)=1;return;
    }
    P8(0x41)|=2;
    if(BOT.transfer_bytes<count){
        if(!D8(0x69)){P8(0x25)|=0x40;D8(0x36)=3;}
        else{P8(0x40)|=1;P8(0x41)|=1;D8(0x36)=2;D8(0x4c)=2;D8(0x34)=0;}
        P8(0x19)&=0xef;D8(0x32)=3;D8(0x33)=3;return;
    }
    P8(0x80)|=2;P8(0x82)|=1;
    u32 left=count;if((int)left>0)do{
        u32 p=BOT.data_pointer;u8 byte=P8(0x83);B8(p)=byte;
        /* Reread after the destination byte store: preserve pointer aliases. */
        BOT.data_pointer=BOT.data_pointer+1;
    }while((int)--left>0);
    P8(0x82)&=0xfe;P8(0x80)&=0xfd;BOT.transfer_bytes-=count;
    if(BOT.transfer_bytes){P8(0x19)|=0x10;D8(0x33)=1;P8(0x41)&=0xfd;return;}
finished:
    D8(0x36)=2;BOT.io_flags|=1;D8(0x33)=2;P8(0x19)&=0xef;
}
FN(native_usb_commit_write)
void native_usb_commit_write(void)
{
    u32 p=D32(0x0c);B8(p+0x271)&=0xf7;p=D32(0x0c);B8(p+0x281)|=8;
    if(native_usb_raw_write(native_usb_storage_device,S32(8),S32(12),(u32)&native_usb_device_ram[0x1cc]))native_usb_backend_diagnostic(0x2a);
}
FN(native_usb_bulk_out_wait)
void native_usb_bulk_out_wait(void)
{
    u8 event=D8(0x17e);
    if(event==8){D8(0x17e)=0;D8(0x78)=0;D8(0x36)=2;D8(0x33)=2;BOT.io_flags|=1;native_usb_commit_write();return;}
    if(event==1){D8(0x17e)=0;D8(0x78)=0;D8(0x33)=0;return;}
    if(event==3){D8(0x17e)=0;if(P8(0x41)&1)native_usb_backend_diagnostic(12);return;}
    if(!D8(0x69)){
        if(!(P8(8)&8))return;u8 busy=P8(0x92);if(busy&0x80)return;
        P8(8)=8;D8(0x78)=(u8)(D8(0x78)+1);if(D8(0x78)<=2)return;
        D8(0x17e)=0;D8(0x78)=0;P8(0x25)|=0x40;D8(0x36)=3;D8(0x32)=3;D8(0x33)=3;
    }else{
        if(!(P8(8)&8)||!(P8(10)&8))return;P8(8)=8;P8(10)=8;D8(0x78)=(u8)(D8(0x78)+1);
        if(D8(0x78)<=2)return;D8(0x17e)=0;D8(0x78)=0;P8(0x25)|=0x40;P8(0x40)|=1;P8(0x41)|=1;
        D8(0x36)=2;D8(0x4c)=2;D8(0x32)=3;D8(0x33)=3;D8(0x34)=0;
    }
}
FN(native_usb_bulk_out)
void native_usb_bulk_out(void)
{switch(D8(0x33)){case 0:native_usb_bulk_out_start();break;case 1:native_usb_bulk_out_wait();break;default:native_usb_backend_diagnostic(11);break;}}
