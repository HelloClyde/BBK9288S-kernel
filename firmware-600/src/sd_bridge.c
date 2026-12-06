/* 9288S file ABI + isolated FAT16 B volume + TSW600 SD transport.
 * The builder supplies relocated native entry points in addresses.h.
 * Integer signatures below deliberately match the native R6-R9/R4 ABI.
 */
#include "addresses.h"
typedef unsigned int U;
typedef unsigned char B;
typedef unsigned short H;
typedef U (*F)(U,U,U,U);
#define FN(p) ((F)(p))
#define BYTE(a) (*(volatile B *)(a))
#define HALF(a) (*(volatile H *)(a))
#define WORD(a) (*(volatile U *)(a))
#define ERR (~0u)

struct State {
    volatile U ready, mounting, current, partition, sectors, error, transfers;
    volatile U pio_error;
    B sector[512];
    B root[4];
    U configured,media_lost;
    U card_sectors,usb_lun,usb_active,usb_dirty,usb_initialized,usb_ejected;
    U open_files,open_finds;
    B usb_sense[2][3],usb_attention[2];
    B mbr_entries[64];
    U usb_prevent;
    U light_saved;
    U board;
    U shutdown_prepared;
};
_Static_assert(__builtin_offsetof(struct State,board)==668,"board diagnostic offset changed");
#define S ((struct State *)STATE_BASE)

#include "board_model.inc"
#include "backlight_600.inc"

U noop(U a,U b,U c,U d) {(void)a;(void)b;(void)c;(void)d;return 0;}

static int present(void) {
    if(!is_tsw600())return 0;
    int available=!(BYTE(0x00300f46)&4);
    if(!available&&S->ready)S->media_lost=1;
    return available;
}
/* Resource manager runs on GUI1 and shares the ordinary storage dispatcher. */
U manager_storage_busy(void) {return S->usb_active||WORD(0x02308c08);}
U manager_sd_present(void) {return present()&&!S->media_lost;}
U manager_fs_error(U drive) {return WORD((drive?B_CURRENT_DRIVE:0x02308840u)+0x264u);}
static int wait_status(U mask,U value) {
    U count=200000;
    while (count--) {
        if (!present()) break;
        if ((HALF(0x003a000a)&mask)==value) return 1;
    }
    S->pio_error=1;
    return 0;
}

/* The reference driver uses DMA for this 512-byte payload. Use the same
 * FIFO/clock polling as its CSD transfer, leaving native DMA/IRAM untouched.
 * Native transport performs data-token and CRC handling around these calls.
 */
U pio_read(U buffer,U b,U c,U d) {
    B *out=(B *)buffer; U i;
    (void)b;(void)c;(void)d;
    for(i=0;i<512;i++) {
        if(!wait_status(0x10,0x10)||!wait_status(0x40,0)) return ERR;
        HALF(0x003a0002)=255;
        if(!wait_status(4,4))return ERR;
        out[i]=(B)HALF(0x003a0000);
    }
    return 0;
}
U pio_write(U buffer,U b,U c,U d) {
    const B *in=(const B *)buffer; U i;
    (void)b;(void)c;(void)d;
    for(i=0;i<512;i++) {
        if(!wait_status(0x10,0x10)||!wait_status(0x40,0))return ERR;
        HALF(0x003a0002)=in[i];
        if(!wait_status(4,4))return ERR;
        (void)HALF(0x003a0000);
    }
    return 0;
}

static U le16(const B *p) {return p[0]|((U)p[1]<<8);}
static U le32(const B *p) {return le16(p)|(le16(p+2)<<16);}
static int sd_read_sector(U lba,B *buffer) {
    U value;
    if(S->media_lost||!present()||lba>=0x400000)return -1;
    S->pio_error=0;
    value=FN(SD_READ)(lba,(U)buffer,0,0);
    if((int)value<0||S->pio_error)return -1;
    S->transfers++;
    return 0;
}

/* Native FAT16 uses a virtual partition at LBA 32. Translate its LBAs to
 * the SD partition, which may start at 0 (superfloppy), 63, 2048, etc.
 */
U b_raw_read(U drive,U lba,U count,U buffer) {
    U i;
    (void)drive;
    if(S->media_lost||lba<32||count>S->sectors||lba-32>S->sectors-count)return ERR;
    FN(0x0209331c)(2,ERR,0,0);
    for(i=0;i<count;i++)if(sd_read_sector(S->partition+lba-32+i,(B *)buffer+512*i))break;
    FN(0x02093274)(2,0,0,0);
    return i==count?0:ERR;
}
U b_raw_write(U drive,U lba,U count,U buffer) {
    U i,value;
    (void)drive;
    if(S->media_lost||!present()||lba<32||count>S->sectors||lba-32>S->sectors-count)return ERR;
    FN(0x0209331c)(2,ERR,0,0);
    for(i=0;i<count;i++) {
        S->pio_error=0;
        value=FN(SD_WRITE)(S->partition+lba-32+i,buffer+512*i,0,0);
        if((int)value<0||S->pio_error)break;
        S->transfers++;
    }
    FN(0x02093274)(2,0,0,0);
    return i==count?0:ERR;
}

static U probe_volume(void) {
    B *v=S->sector; U i,type,start=0,limit=0,total,spc,used,clusters,shift;
    U csd[8];
    S->partition=0;S->sectors=0;S->error=0;
    if(!present()) {S->error=1;return ERR;}
    if((int)FN(SD_INIT)(0,0,0,0)<0) {S->error=2;return ERR;}
    /* Same decoded CSD helper used by the 600 filesystem: +24 is the
     * physical sector count. USB exports the complete card including MBR. */
    if((int)FN(SD_CSD)((U)csd,0,0,0)<0||!csd[6]||csd[6]>0x400000) {
        S->error=11;return ERR;
    }
    S->card_sectors=csd[6];
    if(sd_read_sector(0,v)) {S->error=3;return ERR;}
    if(le16(v+510)!=0xaa55) {S->error=4;return ERR;}
    if(le16(v+11)!=512) {
        for(i=0;i<64;i++)S->mbr_entries[i]=v[446+i];
        for(i=0;i<4;i++) {
            B *e=v+446+16*i;type=e[4];
            if(type==4||type==6||type==14) {
                start=le32(e+8);limit=le32(e+12);break;
            }
        }
        if(i==4||!start||!limit||start>=0x400000||limit>0x400000-start) {
            S->error=5;return ERR;
        }
        if(sd_read_sector(start,v)) {S->error=6;return ERR;}
    }
    total=le16(v+19);if(!total)total=le32(v+32);
    spc=v[13];
    if(le16(v+510)!=0xaa55||le16(v+11)!=512||!spc||(spc&(spc-1))||
       !le16(v+14)||!v[16]||v[16]>2||!le16(v+17)||!le16(v+22)||
       !total||start>S->card_sectors||total>S->card_sectors-start||
       (limit&&total>limit)) {S->error=7;return ERR;}
    used=le16(v+14)+v[16]*le16(v+22)+((le16(v+17)+15)>>4);
    if(used>=total) {S->error=8;return ERR;}
    shift=0;while((1u<<shift)!=spc)shift++;
    clusters=(total-used)>>shift;
    if(clusters<4085||clusters>65524) {S->error=9;return ERR;}
    if((le16(v+22)<<8)<clusters+2) {S->error=10;return ERR;}
    S->partition=start;S->sectors=total;
    return 0;
}

/* Called from the cloned fs_init in place of NAND init. SD setup, card
 * commands and partition reads share the native bus semaphore (ID 2). */
U b_raw_init(U a,U b,U c,U d) {
    U result;
    (void)a;(void)b;(void)c;(void)d;
    FN(0x0209331c)(2,ERR,0,0);
    result=probe_volume();
    FN(0x02093274)(2,0,0,0);
    return result;
}

static U path_drive(U value) {
    const B *p=(const B *)value;
    if(p&&p[0]&&p[1]==':') {
        U first=p[0]&~32u;
        return first=='A'?0:first=='B'?1:2;
    }
    return S->current;
}
static U file_drive(U p) {return p?*(H *)(p+60):0;}
static U find_drive(U p) {return p?*(H *)(p+16):0;}

U mount_b(U a,U b,U c,U d) {
    U result;
    (void)a;(void)b;(void)c;(void)d;
    if(!is_tsw600())return ERR;
    if(!S->configured) {
        FN(0x0209331c)(2,ERR,0,0);
        FN(SD_SETUP)(0,0,0,0);S->configured=1;
        FN(0x02093274)(2,0,0,0);
    }
    if(S->media_lost)return ERR;
    if(S->ready)return present()?0:ERR;
    if(S->mounting||!present())return ERR;
    S->mounting=1;
    result=FN(B_FS_INIT)(0,0,0,0);
    if((int)result==0) {
        WORD(B_CURRENT_DRIVE)=1;
        /* Native path parsing bounds drive IDs using this byte. The B
         * instance owns ID 1; its FAT/cache storage remains independent. */
        BYTE(B_CURRENT_DRIVE+0x234)=2;
        S->ready=1;
    }
    S->mounting=0;
    return result;
}

static U dispatch(U index,U drive,U a,U b,U c,U d) {
    if(drive>1)return ERR;
    if(drive&&S->usb_active)return ERR;
    if(drive&&S->ready&&!present())S->media_lost=1;
    /* After removal, never write a cached old volume to a reinserted card.
     * Existing handles can still be released. Reboot remounts the card. */
    if(drive&&(S->media_lost||!present())&&index!=1&&index!=17)return ERR;
    if(drive&&!S->ready&&(int)mount_b(0,0,0,0)<0)return ERR;
    return FN(drive?b_entries[index]:a_entries[index])(a,b,c,d);
}

/* Generated wrappers retain all 30 original ABI slots and all native call
 * sites. The original A functions remain at their stock addresses.
 */
#define PATH(n) U fs_##n(U a,U b,U c,U d){return dispatch(n,path_drive(a),a,b,c,d);}
#define FILE(n,arg) U fs_##n(U a,U b,U c,U d){return dispatch(n,file_drive(arg),a,b,c,d);}
U fs_0(U a,U b,U c,U d) {
    U drive=path_drive(a),p=dispatch(0,drive,a,b,c,d);
    if(p==ERR)return 0; /* fopen failure is NULL, not a negative pointer. */
    if(drive==1&&p) {*(H *)(p+60)=1;S->open_files++;}
    return p;
}
U fs_1(U a,U b,U c,U d) {
    U drive=file_drive(a),v=dispatch(1,drive,a,b,c,d);
    if(drive==1&&v==0&&S->open_files)S->open_files--;
    return v;
}
FILE(4,a) FILE(5,a)
#define COUNT(n) U fs_##n(U a,U b,U c,U d){U v=dispatch(n,file_drive(d),a,b,c,d);return v==ERR?0:v;}
COUNT(2) COUNT(3)
FILE(6,a) FILE(7,a) FILE(8,a) PATH(9)
U fs_10(U a,U b,U c,U d) {
    U drive=path_drive(a);
    if(drive!=path_drive(b))return ERR;
    return dispatch(10,drive,a,b,c,d);
}
U fs_11(U a,U b,U c,U d) {
    U drive=path_drive(a),value=dispatch(11,drive,a,b,c,d);
    if((int)value==0)S->current=drive;
    return value;
}
PATH(12) PATH(13) PATH(14)
U fs_15(U a,U b,U c,U d) {
    U drive=path_drive(a),value=dispatch(15,drive,a,b,c,d);
    if(drive==1&&(int)value==0) {*(H *)(c+16)=1;S->open_finds++;}
    return value;
}
U fs_16(U a,U b,U c,U d){return dispatch(16,find_drive(a),a,b,c,d);}
U fs_17(U a,U b,U c,U d){
    U drive=find_drive(a),v=dispatch(17,drive,a,b,c,d);
    if(drive==1&&v==0&&S->open_finds)S->open_finds--;
    return v;
}
U fs_18(U a,U b,U c,U d){return dispatch(18,a,a,b,c,d);}
U fs_19(U a,U b,U c,U d){U v=dispatch(19,S->current,a,b,c,d);return v==ERR?0:v;}
U fs_20(U a,U b,U c,U d){return dispatch(20,S->current,a,b,c,d);}
PATH(21)
U fs_22(U a,U b,U c,U d) {
    /* Do not bring up the optional SD bus inside mandatory NAND startup.
     * B is mounted on an explicit B path, file dialog or USB B request.
     */
    return FN(a_entries[22])(a,b,c,d);
}
/* Original format is for internal NAND, not an SD formatter. */
U fs_23(U a,U b,U c,U d){return S->current?ERR:FN(a_entries[23])(a,b,c,d);}
U fs_24(U a,U b,U c,U d) {
    U result=FN(a_entries[24])(a,b,c,d);
    if(S->ready&&!S->usb_active&&(int)FN(b_entries[24])(a,b,c,d)<0)return ERR;
    return result;
}
U fs_25(U a,U b,U c,U d){return dispatch(25,a,a,b,c,d);}
COUNT(26) PATH(27) FILE(28,a)
U fs_29(U a,U b,U c,U d) {
    U result=FN(a_entries[29])(a,b,c,d);
    if(S->ready&&!S->usb_active&&(int)FN(b_entries[29])(a,b,c,d)<0)return ERR;
    return result;
}

/* Use the native popup and original file dialog. The stock S dialog has
 * no drive chooser, so offer the two mounted volumes before opening it.
 * All strings are GBK, as required by the firmware text renderer.
 */
struct MenuItem {B text[20];};
struct MenuInfo {U count;struct MenuItem *items;U x,y,down,style,extended,selected,rectangle,liststyle;};
static struct MenuItem drives[2]={
    {"A: \xc4\xda\xd6\xc3\xb4\xe6\xb4\xa2"},
    {"B: SD\xbf\xa8"}
};
U gui_file_dialog(U parent,U info,U c,U d) {
    U copy[8],i,choice=path_drive(info?WORD(info+16):0),owner=0,result,previous=S->current;
    struct MenuInfo menu;
    (void)c;(void)d;
    if(!info)return ERR;
    if(choice>1)choice=0;
    if(!S->usb_active&&((S->ready&&!S->media_lost&&present())||(int)mount_b(0,0,0,0)==0)) {
        menu.count=2;menu.items=drives;menu.x=20;menu.y=60;menu.down=1;
        menu.style=0;menu.extended=0;menu.selected=choice;menu.rectangle=0;menu.liststyle=0;
        choice=FN(0x0205e672)((U)&menu,(U)&owner,parent,0);
        if(choice>1)return 2; /* native IDCANCEL */
    } else choice=0;
    S->root[0]=(B)('A'+choice);S->root[1]=':';S->root[2]='\\';S->root[3]=0;
    for(i=0;i<8;i++)copy[i]=((U *)info)[i];
    if(path_drive(copy[4])!=choice)copy[4]=(U)S->root;
    S->current=choice;
    result=FN(0x0205b958)(parent,(U)copy,0,0);
    /* Preserve output fields (notably num) while keeping the caller's input
     * defaultDir pointer. The replacement root only belongs to this dialog. */
    for(i=0;i<8;i++)if(i!=4)((U *)info)[i]=copy[i];
    S->current=previous;
    return result;
}

/* Initialized by the boot copy before native startup. The entire reserved
 * extension, including .bss and volume state, is included in the copy. */
U extension_magic=0x36303042;

#include "usb_bridge.inc"
