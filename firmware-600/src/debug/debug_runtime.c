/* SPDX-License-Identifier: GPL-3.0-only
 * Built-in 9288S USB mode selection, using the 9288 Debug CDC/protocol core.
 * Native addresses belong exclusively to the pinned 200608021118 kernel.
 */
#include "debug_core.h"
#include "usb_cdc.h"
#include "usb_platform.h"
#include "usb_delay.h"
#include "input_jobs.h"
#include "debug_config.h"
#include "file_runtime.h"
#include "gui_jobs.h"

typedef unsigned U;
typedef unsigned char B;
typedef unsigned short H;
typedef U (*F)(U,U,U,U);
#define FN(a) ((F)(a))
#define WORD(a) (*(volatile U *)(a))
#define HALF(a) (*(volatile H *)(a))
#define BYTE(a) (*(volatile B *)(a))
#define LOCK() ((int)FN(0x020927de)(0,0,0,0))
#define UNLOCK() ((int)FN(0x02092808)(0,0,0,0))
#define DELAY(t) ((int)FN(0x020934be)((t),0,0,0))
#define TASK 8u
#define PRIORITY 7u /* Same as native USB; above the permanently ready idle task. */
#define STACK_BYTES 8192u
#define SNAPSHOT_BYTES (160u*240u)
enum {D_OFF,D_STARTING,D_RUNNING,D_STOPPING,D_STOPPED,D_FAILED};
enum {E_CONTEXT=-401,E_TASK=-402,E_MEMORY=-403,E_STOP=-404};

struct DebugContext {
    dbg_state core;
    B snapshot[SNAPSHOT_BYTES],input[64],stack[STACK_BYTES];
    B file_buffer[16384];
    U input_count,input_offset,tx_offset,session;
};
struct DebugContext *debug_context;
const U debug_core_layout[]={sizeof(dbg_state),__builtin_offsetof(dbg_state,stop_pending),
    __builtin_offsetof(dbg_state,stop_requested),sizeof(struct DebugContext)};
volatile U debug_state,debug_stop_requested,debug_task_created,debug_polls;
volatile int debug_error;
void *debug_file_buffer(void) {return debug_context?debug_context->file_buffer:0;}
extern U usb_detach(U,U,U,U);
extern U usb_init(U,U,U,U);

static U psr(void) {U n;__asm__ volatile("ld.w %0, %%psr":"=r"(n)::"memory");return n;}
static int task_context(void) {
    return (psr()&0x710u)==0x10u && !BYTE(0x02319e00) && !(BYTE(0x02319e01)&7);
}
static int ram(U address,U size) {
    return address>=0x02000000u && address<0x02800000u && size<=0x02800000u-address;
}
static void zero(void *p,U bytes) {B *out=p;while(bytes--)*out++=0;}
void *memcpy(void *dst,const void *src,U bytes) {
    U i;B *out=dst;const B *in=src;
    for(i=0;i<bytes;i++)out[i]=in[i];
    return dst;
}
void *memset(void *dst,int value,U bytes) {B *out=dst;while(bytes--)*out++=(B)value;return dst;}
static int read_ram(void *unused,U address,B *out,U size) {
    U i;(void)unused;
    if(!ram(address,size))return -(int)DBG_INVALID;
    for(i=0;i<size;i++)out[i]=BYTE(address+i);
    return 0;
}
static int key(void *unused,U scan) {
    (void)unused;
    if(!scan||scan>127)return -(int)DBG_INVALID;
    if(d88_input_pending())return -(int)DBG_BUSY;
    return d88_input_queue(scan)?-(int)DBG_IO:0;
}
static int capture(void *unused,B *out,U capacity,dbg_screen *screen) {
    U mode=BYTE(0x00380200),bpp=1u<<(mode&7),w=WORD(0x023806d4),h=WORD(0x023806d8);
    U x,y,i,value,offset,shift;B palette[16];(void)unused;
    if((mode&7)>2 || !w || !h || w>240 || h>240 || w*h>capacity ||
       ((HALF(0x00380042)+1u)*8u)!=w || HALF(0x0038004c)+1u!=h ||
       HALF(0x00380210)!=0 || w*h*bpp/8>0xa000u)return -(int)DBG_INVALID;
    for(i=0;i<(1u<<bpp);i++) {
        if(mode&0x10)palette[i]=(B)(i*(bpp==1?255:bpp==2?85:17));
        else {value=BYTE(0x00380401+i*4);palette[i]=(B)((value&0xfc)|(value>>6));}
    }
    for(y=0;y<h;y++)for(x=0;x<w;x++) {
        offset=y*(w*bpp/8)+x*bpp/8;shift=8-bpp-((x*bpp)&7);
        out[y*w+x]=palette[(BYTE(0x003c0000+offset)>>shift)&((1u<<bpp)-1)];
    }
    screen->width=w;screen->height=h;screen->bpp=8;screen->stride=w;
    screen->format=1;screen->flags=0;
    return (int)(w*h);
}
void debug_protocol_init(void) {
    dbg_platform p;zero(&p,sizeof(p));
    p.image_id=DEBUG_IMAGE_ID;
    p.caps=DBG_CAP_READ|DBG_CAP_WRITE|DBG_CAP_SCREEN|DBG_CAP_STOP|DBG_CAP_SCRATCH;
    p.flags=DBG_FLAG_HARDWARE_UNVERIFIED|DBG_FLAG_UPTIME_UNAVAILABLE|DBG_FLAG_GUI_KEYS_ONLY;
    p.scratch_address=(U)debug_context->core.scratch;
    p.snapshot=debug_context->snapshot;p.snapshot_capacity=SNAPSHOT_BYTES;
    p.read=read_ram;p.capture=capture;
    if(files_diagnostic.enabled) {
        p.caps|=DBG_CAP_FILES;p.file_rpc=d88_files_rpc;p.file_reset=d88_files_reset;
    }
    d88_input_reset();
    if(d88_input_available()) {p.key=key;p.caps|=DBG_CAP_KEY;}
    dbg_init(&debug_context->core,&p);
    debug_context->input_count=debug_context->input_offset=debug_context->tx_offset=0;
    debug_context->session=usb_get_session();
}

/* Called by the ownership layer only after native task3 and USB IRQ pause.
 * Keep the keyboard Timer3B vector/enable untouched throughout the switch. */
int debug_native_reset(void) {
    usb_detach(0,0,0,0);
    if(LOCK())return E_CONTEXT;
    usb_init(0,0,0,0);
    BYTE(0x000402a6)&=(B)~0x40u;
    return UNLOCK()?E_CONTEXT:0;
}

void debug_service_poll(void) {
    U size,used;int count;const B *reply;struct DebugContext *s=debug_context;
    usb_poll();
    if(usb_diagnostic.phase==USB_CDC_DIAG_POLL && (int)usb_diagnostic.result<0) {
        debug_error=(int)usb_diagnostic.result;debug_stop_requested=1;return;
    }
    if(s->session!=usb_get_session()) {
        s->session=usb_get_session();dbg_reset_session(&s->core);
        s->input_count=s->input_offset=s->tx_offset=0;d88_input_cancel();
    }
    if(d88_input_poll()==-3) {debug_error=E_CONTEXT;debug_stop_requested=1;return;}
    reply=dbg_reply(&s->core,&size);
    if(reply) {
        if(s->tx_offset<size) {
            count=usb_send(reply+s->tx_offset,(int)(size-s->tx_offset));
            if(count>0)s->tx_offset+=(U)count;
        } else if(usb_tx_idle()) {dbg_consume_reply(&s->core);s->tx_offset=0;}
    } else if(usb_get_dtr()) {
        if(s->input_offset==s->input_count) {
            count=usb_receive(s->input,64);s->input_count=count>0?(U)count:0;s->input_offset=0;
        }
        if(s->input_count>s->input_offset) {
            used=dbg_feed(&s->core,s->input+s->input_offset,s->input_count-s->input_offset);
            s->input_offset+=used;
        }
    }
    if(s->core.stop_requested)debug_stop_requested=1;
    debug_polls++;
}

void debug_worker(void) {
    U budget;int result,cleanup;
    result=usb_platform_claim();
    if(!result)result=usb_start();
    if(!result)result=d88_usb_detach_delay();
    if(!result)result=usb_platform_check();
    if(!result&&!debug_stop_requested)result=usb_attach(D88_USB_DETACH_MS);
    if(!result&&!debug_stop_requested)result=d88_files_start();
    if(!result&&!debug_stop_requested) {
        debug_protocol_init();debug_state=D_RUNNING;
        while(!debug_stop_requested) {
            result=usb_platform_check();if(result)break;
            result=d88_files_poll();if(result)break;
            for(budget=0;budget<8&&!debug_stop_requested;budget++)debug_service_poll();
            if(DELAY(1)) {result=E_CONTEXT;break;}
        }
    }
    if(result)debug_error=result;
    debug_state=D_STOPPING;d88_input_cancel();
    do {
        cleanup=d88_files_shutdown_poll();
        if(cleanup<0) {
            debug_error=cleanup;debug_state=D_FAILED;
            /* Preserve owned handles/image until reboot or verified cleanup. */
            for(;;)(void)DELAY(1000);
        }
        if(cleanup) {usb_poll();(void)DELAY(1);}
    } while(cleanup);
    for(budget=0;d88_input_pending()&&budget<64;budget++) {
        if(d88_input_poll()==-3)break;
        (void)DELAY(1);
    }
    for(budget=0;budget<8;budget++) {usb_poll();(void)DELAY(1);}
    usb_stop();cleanup=usb_platform_release();
    if(cleanup==USB_PLATFORM_RELEASE_WAIT_DETACH) {
        cleanup=d88_usb_detach_delay();
        if(!cleanup)cleanup=usb_platform_finish_release(D88_USB_DETACH_MS);
    }
    if(cleanup)debug_error=cleanup;
    debug_state=debug_error?D_FAILED:D_STOPPED;
    FN(0x020939a6)(0,0,0,0); /* Native ext_tsk, retained allocation for next start. */
    for(;;)(void)DELAY(1000);
}

int debug_start(void) {
    U base,slot,old_current,top,i;int result;
    if(!task_context())return E_CONTEXT;
    if(debug_state==D_STARTING||debug_state==D_RUNNING||debug_state==D_STOPPING)return E_TASK;
    if(usb_platform_get_state()!=USB_PLATFORM_IDLE)return E_STOP;
    if(!debug_context) {
        debug_context=(struct DebugContext *)FN(0x020972b4)(sizeof(struct DebugContext),0,0,0);
        if(!debug_context)return E_MEMORY;
        zero(debug_context,sizeof(*debug_context));
    }
    base=WORD(0x022523f8);slot=base+TASK*72;
    if((base&3)||!ram(base,9*72))return E_CONTEXT;
    top=((U)debug_context->stack+STACK_BYTES)&~15u;
    if(LOCK())return E_CONTEXT;
    old_current=WORD(0x02319df8);
    for(i=1;i<=8;i++)if(old_current==base+i*72)break;
    if(i!=1) {(void)UNLOCK();return E_CONTEXT;} /* Built-in menu is GUI task1. */
    if(!debug_task_created) {
        if(WORD(slot+24)||WORD(slot+20)||BYTE(slot+63)) {(void)UNLOCK();return E_TASK;}
        result=(int)FN(0x02092c36)(TASK,(U)debug_worker,PRIORITY,top);
        if(result) {(void)UNLOCK();return result;}
        debug_task_created=1;
    } else if(WORD(slot+24)!=(U)debug_worker||WORD(slot+20)!=top||!(BYTE(slot+63)&16)) {
        (void)UNLOCK();return E_TASK;
    }
    debug_error=0;debug_stop_requested=0;debug_state=D_STARTING;
    result=(int)FN(0x020938e2)(TASK,0,0,0);
    /* Native STA changes the current-TCB word. Restore the actual caller
     * before unlocking, as in the audited 9288 Debug implementation. */
    WORD(0x02319df8)=old_current;
    if(UNLOCK()) {debug_error=E_CONTEXT;debug_state=D_FAILED;return E_CONTEXT;}
    if(result) {debug_error=result;debug_state=D_FAILED;}
    return result;
}
int debug_stop(void) {
    U i;
    if(debug_state==D_STARTING||debug_state==D_RUNNING)debug_stop_requested=1;
    for(i=0;i<512;i++) {
        if(debug_state!=D_STARTING&&debug_state!=D_RUNNING&&debug_state!=D_STOPPING)
            return usb_platform_get_state()==USB_PLATFORM_IDLE?0:E_STOP;
        if(files_diagnostic.enabled) {
            int progress=d88_files_gui_progress();
            if(progress&&progress!=D88_GUI_JOBS_BUSY)return E_STOP;
        }
        if(DELAY(1))return E_CONTEXT;
    }
    return E_STOP;
}
struct MenuItem {B text[20];};
struct MenuInfo {U count;struct MenuItem *items;U x,y,down,style,extended,selected,rectangle,liststyle;};
static struct MenuItem modes[2]={
    {"\xc6\xd5\xcd\xa8\xb4\xc5\xc5\xcc\xc4\xa3\xca\xbd"},
    {"Debug \xb5\xf7\xca\xd4\xc4\xa3\xca\xbd"}
};
U usb_mode_menu(U a,U b,U c,U d) {
    U owner=0,choice,i;int result;char message[]="Debug error: 00000000";
    struct MenuInfo menu={2,modes,8,60,1,0x98800000u,8,0,0,0};
    menu.selected=(debug_state==D_STARTING||debug_state==D_RUNNING);
    /* HWND 0 is the full desktop. 02380668 is the 20-pixel status bar;
     * using it as popup owner makes a two-row menu fail its height check. */
    choice=FN(0x0205e672)((U)&menu,(U)&owner,0,0);
    if(choice>1)return 0;
    if(!choice) {
        result=debug_stop();
        if(!result)return FN(0x02043408)(a,b,c,d);
    } else {
        result=debug_state==D_RUNNING||debug_state==D_STARTING?0:debug_start();
        if(!result) {
            for(i=0;i<256&&debug_state==D_STARTING;i++)if(DELAY(1))break;
            if(debug_state==D_RUNNING)return 0;
            result=debug_error?debug_error:E_CONTEXT;
        }
    }
    for(i=0;i<8;i++)message[13+i]="0123456789ABCDEF"[((U)result>>(28-4*i))&15];
    FN(0x0202a60a)(WORD(0x02380668),(U)message,(U)"USB Debug",0x100000);
    return (U)result;
}
