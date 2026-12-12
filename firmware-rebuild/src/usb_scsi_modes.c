#include "usb_transport_abi.h"
FN(native_usb_find_mode_page)
void native_usb_find_mode_page(u32 page)
{
    page=(u8)page;BOT.page_pointer=(u32)native_usb_mode_pages;BOT.page_bytes=0;
    for(unsigned i=0;i<3;++i){
        u32 p=BOT.page_pointer;
        if(B8(p)==page){BOT.page_bytes=(u8)(B8(p+1)+2);BOT.mask_pointer=p+36;return;}
        BOT.page_pointer=p+B8(p+1)+2;
    }
}
FN(native_usb_compare_mode_page)
u32 native_usb_compare_mode_page(void)
{
    u32 input=D32(0x48),page=BOT.page_pointer;
    if(B8(input)!=B8(page))return 0;if(B8(input+1)!=B8(page+1))return 0;
    u32 index=2,length=BOT.page_bytes,mask=BOT.mask_pointer;
    for(;index<length;++index){u8 value=B8(input+index),expected=B8(page+index);
        u32 diff=expected^value;if(diff && (diff&~(u32)B8(mask+index)))break;}
    return index==BOT.page_bytes;
}
FN(native_usb_commit_mode_select)
u32 native_usb_commit_mode_select(void)
{
    u32 okay=1;D32(0x44)=BOT.device_bytes;
    if(D32(0x44)<=7){native_usb_sense_length();okay=0;}
    else{
        D32(0x44)-=8;D32(0x48)=(u32)&BOT.data[8];
        while(D32(0x44)){
            native_usb_find_mode_page(B8(D32(0x48)));u32 length=BOT.page_bytes;
            if(!length){native_usb_sense_parameter();okay=0;break;}
            if(D32(0x44)<length){native_usb_sense_length();okay=0;break;}
            if(!native_usb_compare_mode_page()){native_usb_sense_parameter();okay=0;break;}
            length=BOT.page_bytes;D32(0x44)-=length;D32(0x48)+=length;
        }
    }
    if(okay==1)native_usb_clear_sense();return okay;
}
FN(native_usb_mode_sense)
u32 native_usb_mode_sense(void)
{
    BOT.device_bytes=cdb_count();if(native_usb_check(1))return 0;
    if((D8(0x1be)&0xc0)==0xc0){native_usb_sense_saving();return 0;}
    u32 page=D8(0x1be)&0x3f;native_usb_find_mode_page(page);
    if(page!=0x3f && !BOT.page_bytes){native_usb_sense_field();return 0;}
    if(page==0x3f){BOT.page_bytes=36;BOT.page_pointer=(u32)native_usb_mode_pages;BOT.mask_pointer=(u32)native_usb_mode_pages+36;}
    BOT.data_pointer=(u32)BOT.data;for(unsigned i=0;i<8;++i)BOT.data[i]=0;
    BOT.data[1]=(u8)(BOT.page_bytes+6);
    u32 length=BOT.page_bytes;
    if((D8(0x1be)&0xc0)!=0x40){u32 p=BOT.page_pointer;for(unsigned i=0;i<length;++i)BOT.data[i+8]=B8(p+i);}
    else{u32 p=BOT.mask_pointer;for(unsigned i=0;i<length;++i)BOT.data[i+8]=B8(p+i);}
    u32 total=BOT.page_bytes+8;if(BOT.device_bytes>total)BOT.device_bytes=total;native_usb_clear_sense();return 1;
}
