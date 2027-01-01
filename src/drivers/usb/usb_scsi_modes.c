/* SPDX-License-Identifier: Apache-2.0
 * The ROM holds three mode pages and the matching change masks. The
 * page lengths come from each record, even though the stock pages all
 * happen to have the same size. Preserve volatile byte access order.
 */
#include "native_usb_scsi_records.h"

FN(native_usb_find_mode_page)
void native_usb_find_mode_page(u32 page)
{
    page=(u8)page;
    BOT.page_pointer=(u32)native_usb_mode_pages;
    BOT.page_bytes=0;
    for(unsigned i=0;i<SCSI_PAGE_COUNT;++i){
        u32 p=BOT.page_pointer;
        if(B8(p)==page){
            BOT.page_bytes=(u8)(B8(p+SCSI_PAGE_LENGTH_OFFSET)+SCSI_PAGE_HEADER_BYTES);
            BOT.mask_pointer=p+SCSI_PAGE_MASK_OFFSET;
            return;
        }
        BOT.page_pointer=p+B8(p+SCSI_PAGE_LENGTH_OFFSET)+SCSI_PAGE_HEADER_BYTES;
    }
}

FN(native_usb_compare_mode_page)
u32 native_usb_compare_mode_page(void)
{
    u32 input=USB_DEVICE.transfer48,page=BOT.page_pointer;
    if(B8(input)!=B8(page))return 0;
    if(B8(input+SCSI_PAGE_LENGTH_OFFSET)!=B8(page+SCSI_PAGE_LENGTH_OFFSET))return 0;
    u32 index=SCSI_PAGE_HEADER_BYTES,length=BOT.page_bytes,mask=BOT.mask_pointer;
    for(;index<length;++index){
        u8 value=B8(input+index),expected=B8(page+index);
        u32 diff=expected^value;
        if(diff && (diff&~(u32)B8(mask+index)))break;
    }
    return index==BOT.page_bytes;
}

FN(native_usb_commit_mode_select)
u32 native_usb_commit_mode_select(void)
{
    u32 okay=1;
    USB_DEVICE.transfer44=BOT.device_bytes;
    if(USB_DEVICE.transfer44<SCSI_MODE_HEADER_BYTES){
        native_usb_sense_length();
        okay=0;
    }else{
        USB_DEVICE.transfer44-=SCSI_MODE_HEADER_BYTES;
        USB_DEVICE.transfer48=(u32)&BOT.data[SCSI_MODE_HEADER_BYTES];
        while(USB_DEVICE.transfer44){
            native_usb_find_mode_page(B8(USB_DEVICE.transfer48));
            u32 length=BOT.page_bytes;
            if(!length){native_usb_sense_parameter();okay=0;break;}
            if(USB_DEVICE.transfer44<length){native_usb_sense_length();okay=0;break;}
            if(!native_usb_compare_mode_page()){native_usb_sense_parameter();okay=0;break;}
            length=BOT.page_bytes;
            USB_DEVICE.transfer44-=length;
            USB_DEVICE.transfer48+=length;
        }
    }
    if(okay==1)native_usb_clear_sense();
    return okay;
}

FN(native_usb_mode_sense)
u32 native_usb_mode_sense(void)
{
    BOT.device_bytes=cdb_count();
    if(native_usb_check(SCSI_DATA_IN))return 0;
    if((USB_DEVICE.command.cdb[2]&SCSI_PAGE_CONTROL)==SCSI_SAVED){
        native_usb_sense_saving();
        return 0;
    }
    u32 page=USB_DEVICE.command.cdb[2]&SCSI_PAGE_ALL;
    native_usb_find_mode_page(page);
    if(page!=SCSI_PAGE_ALL && !BOT.page_bytes){native_usb_sense_field();return 0;}
    if(page==SCSI_PAGE_ALL){
        BOT.page_bytes=sizeof(UsbScsiModePages);
        BOT.page_pointer=(u32)native_usb_mode_pages;
        BOT.mask_pointer=(u32)native_usb_mode_pages+SCSI_PAGE_MASK_OFFSET;
    }
    BOT.data_pointer=(u32)BOT.data;
    for(unsigned i=0;i<SCSI_MODE_HEADER_BYTES;++i)BOT.data[i]=0;
    BOT.data[SCSI_MODE_LENGTH_OFFSET]=(u8)(BOT.page_bytes+SCSI_MODE_LENGTH_EXTRA);
    u32 length=BOT.page_bytes;
    if((USB_DEVICE.command.cdb[2]&SCSI_PAGE_CONTROL)!=SCSI_CHANGEABLE){
        u32 p=BOT.page_pointer;
        for(unsigned i=0;i<length;++i)BOT.data[i+SCSI_MODE_HEADER_BYTES]=B8(p+i);
    }else{
        u32 p=BOT.mask_pointer;
        for(unsigned i=0;i<length;++i)BOT.data[i+SCSI_MODE_HEADER_BYTES]=B8(p+i);
    }
    u32 total=BOT.page_bytes+SCSI_MODE_HEADER_BYTES;
    if(BOT.device_bytes>total)BOT.device_bytes=total;
    native_usb_clear_sense();
    return 1;
}
