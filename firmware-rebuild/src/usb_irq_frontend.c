#include "usb_task_abi.h"
/* CPU-only entry frames. All status decoding/queue policy is normal C. */
#define IRQ(n,body) FN(n) __attribute__((naked)) void n(void){ \
    __asm__ volatile("pushn %r15\nld.w %r0, %alr\nld.w %r1, %ahr\npushn %r1\ncall " #body "\npopn %r1\nld.w %ahr, %r1\nld.w %alr, %r0\npopn %r15\nreti\n"); }
IRQ(native_usb_dma_irq,native_usb_commit_write)
IRQ(native_usb_timer0_irq,native_usb_tick_irq_body)
IRQ(native_usb_timer1_irq,native_usb_tick_irq_body)
IRQ(native_usb_irq,native_usb_collect_irq)
FN(native_usb_task_entry) __attribute__((naked)) void native_usb_task_entry(void)
{
    __asm__ volatile("pushn %r0\nld.w %r0, %psr\nor %r0, 16\nld.w %psr, %r0\npopn %r0\n"
      "pushn %r15\nld.w %r0, %alr\nld.w %r1, %ahr\npushn %r1\ncall native_usb_task\n"
      "popn %r1\nld.w %ahr, %r1\nld.w %alr, %r0\npopn %r15\nreti\n");
}
FN(native_usb_tick_irq_body) void native_usb_tick_irq_body(void)
{D8(0x3d)=D8(0x3d)+1;B8(0x40285)|=2;}
FN(native_usb_collect_irq) void native_usb_collect_irq(void)
{
    native_usb_irq_sample_bytes[0]=P8(0);D8(0x10)|=native_usb_irq_sample_bytes[0];
    if(native_usb_irq_sample_bytes[0]&128){
        native_usb_irq_sample_bytes[4]=P8(1);
        if(native_usb_irq_sample_bytes[4]&64)P8(0x11)&=0xbf;
        D8(0x14)|=native_usb_irq_sample_bytes[4];P8(1)=native_usb_irq_sample_bytes[4];
    }
    if(native_usb_irq_sample_bytes[0]&64){
        native_usb_irq_sample_bytes[8]=P8(2);P8(2)=native_usb_irq_sample_bytes[8];D8(0x18)|=native_usb_irq_sample_bytes[8];
        if(native_usb_irq_sample_bytes[8]&1){native_usb_irq_sample_bytes[24]=P8(8);P8(8)=native_usb_irq_sample_bytes[24];D8(0x28)|=native_usb_irq_sample_bytes[24];}
        if(native_usb_irq_sample_bytes[8]&2){native_usb_irq_sample_bytes[28]=P8(9);P8(9)=native_usb_irq_sample_bytes[28];D8(0x2c)|=native_usb_irq_sample_bytes[28];}
        if(native_usb_irq_sample_bytes[8]&4){native_usb_irq_sample_bytes[32]=P8(10);P8(10)=native_usb_irq_sample_bytes[32];D8(0x30)|=native_usb_irq_sample_bytes[32];}
    }
    if(native_usb_irq_sample_bytes[0]&32){native_usb_irq_sample_bytes[12]=P8(3);P8(3)=native_usb_irq_sample_bytes[12];D8(0x1c)|=native_usb_irq_sample_bytes[12];}
    if(native_usb_irq_sample_bytes[0]&16){native_usb_irq_sample_bytes[16]=P8(4);P8(4)=native_usb_irq_sample_bytes[16];D8(0x20)|=native_usb_irq_sample_bytes[16];}
    if(native_usb_irq_sample_bytes[0]&2){native_usb_irq_sample_bytes[20]=P8(7);D8(0x24)|=native_usb_irq_sample_bytes[20];P8(7)=native_usb_irq_sample_bytes[20];}
    P8(0)=native_usb_irq_sample_bytes[0]&0xfe;B8(0x402a9)=64;native_ros_iset_flg(2,1);
}
FN(native_usb_decode_endpoint_flags) void native_usb_decode_endpoint_flags(void)
{
    if(D8(0x18)&1){
        if(D8(0x17d)==7)D8(0x28)=0;
        else{
            D8(0x28)&=P8(0x18);if(D8(0x28)&2)D8(0x17d)=6;
            if(D8(0x28)&1)D8(0x17d)=3;if(D8(0x28)&32)D8(0x17d)=4;if(D8(0x28)&16)D8(0x17d)=1;D8(0x28)=0;
        }
    }
    if(D8(0x18)&2){
        if(D8(0x17e)==8)D8(0x2c)=0;
        else{
            D8(0x2c)&=P8(0x19);if(D8(0x2c)&2)D8(0x17e)=6;
            if(D8(0x2c)&1)D8(0x17e)=3;if(D8(0x2c)&32)D8(0x17e)=4;if(D8(0x2c)&16)D8(0x17e)=1;D8(0x2c)=0;
        }
    }
    if(D8(0x18)&4){
        D8(0x30)&=P8(0x1a);if(D8(0x30)&2)D8(0x17f)=6;
        if(D8(0x30)&1)D8(0x17f)=3;if(D8(0x30)&32)D8(0x17f)=4;if(D8(0x30)&16)D8(0x17f)=1;D8(0x30)=0;
    }
    D8(0x18)=0;
}
FN(native_usb_decode_irq_flags) void native_usb_decode_irq_flags(void)
{
    native_usb_ie_clear();
    if(D8(0x10)&128){
        if(D8(0x14)&128){u32 vbus=(u8)native_usb_vbus();if(!vbus){D8(0x3c)|=2;D8(0x10)=vbus;}}
        else if(D8(0x14)&32){D8(0x3c)|=4;D8(0x10)=0;}
        else if(D8(0x14)&16){D8(0x3c)|=8;D8(0x10)=0;}
        if(D8(0x14)&1){u32 address=P8(0x38)&127;D8(0x54)=address!=0;}D8(0x14)=0;
    }
    if(D8(0x10)&16){if(D8(0x20)&128)D8(0x17c)=7;if(D8(0x20)&2)D8(0x17d)=7;if(D8(0x20)&1)D8(0x17e)=8;}
    if(D8(0x10)&2){
        D8(0x24)&=P8(0x17);if(D8(0x24)&2)D8(0x17c)=6;if(D8(0x24)&1)D8(0x17c)=3;
        if(D8(0x24)&32)D8(0x17c)=4;if(D8(0x24)&16)D8(0x17c)=1;D8(0x24)=0;
    }
    if(D8(0x10)&64)native_usb_decode_endpoint_flags();
    if(P8(0)&1)D8(0x68)|=1;D8(0x10)=0;native_usb_ie_set();
}
