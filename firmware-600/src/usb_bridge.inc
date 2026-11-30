/* Extend the stock 9288S BOT/SCSI state machine. The 600 reference uses
 * the same CBW layout and raw USB entry ABI, but also rejects LUN != 0.
 * Keep endpoint/DMA handling native; LUN 1 uses the transplanted SD driver.
 */
#define CBW 0x02308d8cu
#define CDB 0x02308dbcu
#define USB_STATUS 0x02308c4cu
#define USB_SENSE 0x02308dc8u
#define USB_ATTENTION 0x02318de8u
#define USB_LAST_LBA 0x02318dd0u
#define USB_BLOCK 0x02318dd4u
#define USB_BYTES 0x02318de0u
#define USB_RESPONSE 0x02318dd8u
#define USB_BUFFER 0x02308dccu

static U usb_fail(U key,U asc,U ascq) {
    BYTE(USB_SENSE)=key;BYTE(USB_SENSE+1)=asc;BYTE(USB_SENSE+2)=ascq;
    BYTE(USB_STATUS)=1;
    return 1;
}
static void usb_save_sense(void) {
    U i,lun=S->usb_lun;
    if(lun>1)return;
    for(i=0;i<3;i++)S->usb_sense[lun][i]=BYTE(USB_SENSE+i);
    S->usb_attention[lun]=BYTE(USB_ATTENTION)&1;
}
static void usb_select(U lun) {
    U i;
    if(!S->usb_initialized) {
        S->usb_attention[0]=BYTE(USB_ATTENTION)&1;
        S->usb_attention[1]=1;
        S->usb_initialized=1;
    }
    usb_save_sense();S->usb_lun=lun;
    for(i=0;i<3;i++)BYTE(USB_SENSE+i)=S->usb_sense[lun][i];
    BYTE(USB_ATTENTION)=(BYTE(USB_ATTENTION)&~1u)|S->usb_attention[lun];
    WORD(USB_LAST_LBA)=lun?(S->card_sectors?S->card_sectors-1:0):WORD(0x02308c00);
    WORD(USB_BLOCK)=512;
}

/* The menu calls USB_Init again, even when the cable has not been removed.
 * Its native reset only knows about LUN 0. Never carry bridge state across
 * that new session, or save the old LUN's sense over the native reset state.
 * A BOT/class reset is different: keep host ownership and dirty caches until
 * an actual session end; resetting transport must not flush guest FAT caches.
 */
static void usb_reset_transport(void) {
    U i;
    S->usb_lun=0;S->usb_initialized=0;
    for(i=0;i<6;i++)((B *)S->usb_sense)[i]=0;
    S->usb_attention[0]=0;S->usb_attention[1]=1;
    WORD(USB_LAST_LBA)=WORD(0x02308c00);
}
U usb_bot_init(U a,U b,U c,U d) {
    U result=FN(0x02085992)(a,b,c,d);
    if(is_tsw600())usb_reset_transport();
    return result;
}

/* Defined below: returns B to guest ownership with layout/cache checks. */
U usb_end_b(U a,U b,U c,U d);
U usb_init(U a,U b,U c,U d) {
    if(is_tsw600()) {
        /* Stop the old endpoint session before reading/reloading B caches. */
        if(S->usb_active)FN(0x020841ac)(0,0,0,0);
        usb_end_b(0,0,0,0);
        S->usb_ejected=0;S->usb_prevent=0;
        usb_reset_transport();
    }
    return FN(0x020838be)(a,b,c,d);
}

U usb_decode_cbw(U a,U b,U c,U d) {
    U lun=BYTE(CBW+13),length=BYTE(CBW+14),value;
    if(!is_tsw600())return FN(0x020857ec)(a,b,c,d);
    /* Let the native invalid-CBW path handle bad LUN/length. Bound its CDB
     * copy to its 12-byte command area; all supported native CDBs fit there. */
    if(lun<=1&&length&&length<=16) {
        BYTE(CBW+13)=0;
        if(length>12)BYTE(CBW+14)=12;
        value=FN(0x020857ec)(a,b,c,d);
        BYTE(CBW+13)=lun;BYTE(CBW+14)=length;
        if(WORD(CBW)==0x43425355u)usb_select(lun);
    } else {
        BYTE(CBW+13)=255;value=FN(0x020857ec)(a,b,c,d);
        BYTE(CBW+13)=lun;
    }
    return value;
}

U usb_get_max_lun(U a,U b,U c,U d) {
    U result=FN(0x02086c20)(a,b,c,d);
    if(result==0)BYTE(0x02308c7c)=is_tsw600()?1:0;
    return result;
}

static int usb_begin_b(void) {
    U i;
    if(!is_tsw600())return -1;
    if(S->usb_ejected||S->media_lost||!present())return -1;
    if(S->usb_active)return 0;
    /* No live file/search handles may coexist with host block ownership. */
    if((int)mount_b(0,0,0,0)<0)return -1;
    S->usb_active=1; /* gate new calls before waiting for native FAT flush */
    if((int)FN(b_entries[29])(0,0,0,0)<0) {S->usb_active=0;return -1;}
    /* Inspect the native pool as well as wrapper counts: an fopen can have
     * allocated its object before returning through the counting wrapper. */
    for(i=0;i<100;i++)if(WORD(B_CURRENT_DRIVE+0xa4+4*i)) {S->usb_active=0;return -2;}
    if(S->open_files||S->open_finds) {S->usb_active=0;return -2;}
    S->usb_dirty=0;
    return 0;
}

U usb_check(U a,U b,U c,U d) {
    U result=FN(0x02086ee0)(a,b,c,d),op=BYTE(CDB);
    int ready;
    if(result||S->usb_lun!=1||op==3||op==0x12)return result;
    ready=usb_begin_b();
    if(ready)return usb_fail(2,ready==-2?4:0x3a,ready==-2?1:0);
    WORD(USB_LAST_LBA)=S->card_sectors-1;
    return 0;
}
U usb_test_ready(U a,U b,U c,U d) {
    if(S->usb_lun!=1)return FN(0x02087180)(a,b,c,d);
    WORD(USB_BYTES)=0;
    if(usb_check(255,0,0,0))return 0;
    /* NAND's legacy TUR emits a periodic medium-change notification. SD
     * changes are driven by the real card input and per-LUN attention. */
    FN(0x02086f9c)(0,0,0,0);return 1;
}

/* Refresh native B caches after host ownership ends. A changed partition
 * layout/BPB needs a reboot; never flush pre-USB caches over host changes. */
U usb_end_b(U a,U b,U c,U d) {
    B sector[512];U i,changed=0;
    (void)a;(void)b;(void)c;(void)d;
    if(!S->usb_active)return 0;
    if(!S->usb_dirty) {S->usb_active=0;return 0;}
    S->usb_dirty=0;
    FN(0x0209331c)(2,ERR,0,0);
    if(S->partition) {
        if(sd_read_sector(0,sector))changed=1;
        else for(i=0;i<64;i++)if(sector[446+i]!=S->mbr_entries[i])changed=1;
    }
    if(sd_read_sector(S->partition,sector))changed=1;
    else for(i=11;i<36;i++)if(sector[i]!=S->sector[i])changed=1;
    FN(0x02093274)(2,0,0,0);
    if(changed||S->media_lost) {S->media_lost=1;S->usb_active=0;return ERR;}
    if((int)FN(b_entries[24])(0,0,0,0)<0) {S->media_lost=1;S->usb_active=0;return ERR;}
    if((int)FN(b_entries[11])((U)"B:\\",0,0,0)<0) {S->media_lost=1;S->usb_active=0;return ERR;}
    S->usb_active=0;
    return 0;
}
U usb_detach(U a,U b,U c,U d) {
    U result=FN(0x020841ac)(a,b,c,d);
    if(is_tsw600()) {
        usb_end_b(0,0,0,0);
        usb_reset_transport();S->usb_ejected=0;S->usb_prevent=0;
    }
    return result;
}

static U usb_block_io(U writing,U lba,U count,U buffer) {
    U i,value;
    if(!count)return 0;
    if(count>128||lba>=S->card_sectors||count>S->card_sectors-lba)
        return usb_fail(5,0x21,0);
    if(usb_begin_b())return usb_fail(2,0x3a,0);
    if(writing&&(BYTE(0x00300f46)&8))return usb_fail(7,0x27,0);
    FN(0x0209331c)(2,ERR,0,0);
    if(writing)S->usb_dirty=1; /* also invalidate after a partial failure */
    for(i=0;i<count;i++) {
        if(!present()||S->media_lost)break;
        S->pio_error=0;
        value=FN(writing?SD_WRITE:SD_READ)(lba+i,buffer+512*i,0,0);
        if((int)value<0||S->pio_error)break;
        S->transfers++;
    }
    FN(0x02093274)(2,0,0,0);
    if(i!=count) {
        /* Never send stale A-volume buffer contents on an SD read failure. */
        if(!writing)for(i=0;i<count*512;i++)((B *)buffer)[i]=0;
        return usb_fail(3,writing?0x0c:0x11,0);
    }
    return 0;
}
U usb_raw_read(U a,U b,U c,U d) {
    if(S->usb_lun!=1)return FN(0x02082052)(a,b,c,d);
    usb_block_io(0,b,c,d);
    /* Native caller halts on nonzero. SCSI sense/CSW carries SD failures. */
    return 0;
}
U usb_raw_write(U a,U b,U c,U d) {
    if(S->usb_lun!=1)return FN(0x0208206a)(a,b,c,d);
    usb_block_io(1,b,c,d);return 0;
}

static U usb_rw10(U writing,U a,U b,U c,U d) {
    U count=(BYTE(CDB+7)<<8)|BYTE(CDB+8),lba,i;
    if(S->usb_lun!=1)return FN(writing?0x02087af6:0x020878f6)(a,b,c,d);
    if(!count) {
        WORD(USB_BYTES)=0;
        if(usb_check(255,0,0,0))return 0;
        FN(0x02086f9c)(0,0,0,0);return 1;
    }
    WORD(USB_BYTES)=count*512;
    if(usb_check(writing?0:1,0,0,0))return 0;
    lba=0;for(i=2;i<6;i++)lba=(lba<<8)|BYTE(CDB+i);
    if(count>128||lba>=S->card_sectors||count>S->card_sectors-lba) {
        WORD(USB_BYTES)=0;usb_fail(5,count>128?0x24:0x21,0);return 0;
    }
    if(writing&&(BYTE(0x00300f46)&8)) {
        WORD(USB_BYTES)=0;usb_fail(7,0x27,0);return 0;
    }
    return FN(writing?0x02087af6:0x020878f6)(a,b,c,d);
}
U usb_read10(U a,U b,U c,U d){return usb_rw10(0,a,b,c,d);}
U usb_write10(U a,U b,U c,U d){return usb_rw10(1,a,b,c,d);}

U usb_start_stop(U a,U b,U c,U d) {
    U eject=BYTE(CDB+4)&2,start=BYTE(CDB+4)&1;
    if(S->usb_lun!=1)return FN(0x02087a2a)(a,b,c,d);
    if(eject&&!start&&S->usb_prevent) {WORD(USB_BYTES)=0;usb_fail(5,0x53,2);return 0;}
    if(start)S->usb_ejected=0;
    WORD(USB_BYTES)=0;
    if(usb_check(255,0,0,0))return 0;
    if(eject&&!start) {usb_end_b(0,0,0,0);S->usb_ejected=1;}
    FN(0x02086f9c)(0,0,0,0);return 1;
}
U usb_prevent_allow(U a,U b,U c,U d) {
    if(S->usb_lun!=1)return FN(0x0208778c)(a,b,c,d);
    WORD(USB_BYTES)=0;
    if(usb_check(255,0,0,0))return 0;
    S->usb_prevent=BYTE(CDB+4)&1;
    FN(0x02086f9c)(0,0,0,0);return 1;
}
U usb_inquiry(U a,U b,U c,U d) {
    static const B label[16]="TSW600 SD Card  ";
    U value=FN(0x02087262)(a,b,c,d),i;
    if(S->usb_lun!=1||value!=1)return value;
    for(i=0;i<36;i++)BYTE(USB_BUFFER+i)=BYTE(0x0224d848+i);
    BYTE(USB_BUFFER+1)|=0x80; /* removable medium, unlike the NAND LUN */
    for(i=0;i<16;i++)BYTE(USB_BUFFER+16+i)=label[i];
    WORD(USB_RESPONSE)=USB_BUFFER;
    return value;
}
U usb_unknown(U a,U b,U c,U d) {
    U op=BYTE(CDB),i;
    if(S->usb_lun!=1||(op!=0x35&&op!=0x1a))return FN(0x020878c8)(a,b,c,d);
    WORD(USB_BYTES)=op==0x1a?BYTE(CDB+4):0;
    if(usb_check(op==0x1a?1:255,0,0,0))return 0;
    if(op==0x1a) {
        for(i=0;i<4;i++)BYTE(USB_BUFFER+i)=0;
        BYTE(USB_BUFFER)=3;
        if(BYTE(0x00300f46)&8)BYTE(USB_BUFFER+2)=0x80;
        WORD(USB_RESPONSE)=USB_BUFFER;
        if(WORD(USB_BYTES)>4)WORD(USB_BYTES)=4;
    }
    FN(0x02086f9c)(0,0,0,0);return 1;
}
