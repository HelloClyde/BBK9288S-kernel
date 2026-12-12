/* SPDX-License-Identifier: Apache-2.0 */
#include "gui_event_internal.h"

EVENT_FN(native_gui_event_Enqueue)
unsigned native_gui_event_Enqueue(native_addr32 queue,const native_message *message)
{
    volatile native_gui_queue_fields *q=(volatile native_gui_queue_fields*)queue;
    int next=(int)native_runtime_signed_remainder((unsigned)q->write_index+1,(unsigned)q->capacity);
    if(next==q->read_index)return 0;
    native_runtime_memcpy(q->ring+(unsigned)q->write_index*28,(unsigned)message,28);
    int index=(int)((unsigned)q->write_index+1);q->write_index=index;
    if(index>=q->capacity)q->write_index=0;
    q->flags|=0x40000000;return 1;
}

EVENT_FN(native_gui_event_MouseState)
int native_gui_event_MouseState(int *x,int *y,unsigned *buttons)
{
    int xx=LIFE_INPUT->GetMouseX();EVENT_I32(0x2293368)=xx;*x=xx;
    int yy=LIFE_INPUT->GetMouseY();EVENT_I32(0x229336c)=yy;*y=yy;
    *buttons=(unsigned)LIFE_INPUT->GetMouseButton();
    if(EVENT_I32(0x23806a8)!=EVENT_I32(0x2293368) ||
       EVENT_I32(0x2293370)!=EVENT_I32(0x229336c)){
        EVENT_I32(0x23806a8)=EVENT_I32(0x2293368);
        EVENT_I32(0x2293370)=EVENT_I32(0x229336c);return 1;
    }
    return 0;
}

EVENT_FN(native_gui_event_Collect)
int native_gui_event_Collect(int flags,NativeGuiInputEvent *event)
{
    NativeGuiInputEvent *cached=(NativeGuiInputEvent*)0x23806ac;
    if(flags&8){event->type=4;event->state=0;return 1;}
    if(flags&16){event->type=4;event->state=1;return 1;}
    if(flags&4){event->type=3;event->time=0x3fc0;return 1;}
    unsigned now=LIFE_WORD(0x2293718);
    if(!flags){
        if(now<LIFE_WORD(0x229338c))return 0;
        LIFE_WORD(0x229338c)=now+LIFE_WORD(0x2293388);
        if(cached->type==1 && cached->action==1){
            native_runtime_memcpy((unsigned)event,(unsigned)cached,28);
            event->y|=0xf000;return 1;
        }
        if(!(cached->type==2 && (cached->action==1 || cached->action==16 || cached->action==256)))
            LIFE_WORD(0x229338c)=LIFE_WORD(0x2293718)+LIFE_WORD(0x2293384);
        event->type=0;event->time=LIFE_WORD(0x2293718);return 1;
    }
    LIFE_WORD(0x229338c)=now+LIFE_WORD(0x2293384);
    unsigned buttons=0;
    if(flags&1){
        event->type=2;
        if(native_gui_event_MouseState(&event->x,&event->y,&buttons)){
            event->action=0;
            if(LIFE_WORD(0x23806a4)==buttons)return 1;
        }else buttons=0;
        if(!(LIFE_WORD(0x23806a4)&4) && (buttons&4)){event->action=1;goto mouse;}
        if((LIFE_WORD(0x23806a4)&4) && !(buttons&4)){event->action=2;goto mouse;}
    }
    if(flags&2){
        event->type=1;
        const signed char *keys=LIFE_INPUT->GetKeyboardState();
        volatile unsigned char *previous=(volatile unsigned char*)0x2293374;
        const signed char *translation=(const signed char*)0x20cf3b4;
        unsigned char zero=0;
        for(unsigned i=0;i<=8;++i){
            if(!previous[i] && keys[i])event->action=1;
            else if(previous[i] && !keys[i])event->action=2;
            else{
                ((volatile unsigned char*)keys)[i]=zero;previous[i]=zero;continue;
            }
            event->x=translation[i+(LIFE_WORD(0x23806d0)<<3)];
        }
        event->y=(int)LIFE_WORD(0x23806c8);
        native_runtime_memcpy(0x2293374,(unsigned)keys,9);
        goto save;
    }
    cached->type=0;return 0;
mouse:
    LIFE_WORD(0x2293380)&=0xffff0fff;
    LIFE_WORD(0x23806a4)=buttons;
    if(buttons&4)LIFE_WORD(0x2293380)|=0x1000;
    if(LIFE_WORD(0x23806a4)&1)LIFE_WORD(0x2293380)|=0x2000;
    event->buttons=LIFE_WORD(0x2293380);
save:
    native_runtime_memcpy((unsigned)cached,(unsigned)event,28);return 1;
}

EVENT_FN(native_gui_event_Convert)
/* The pinned backend schedules an address ADD between CMP and JREQ here at
 * -Oz, changing CCR and ignoring Collect's zero result. Keep this function
 * locally unoptimized; the machine/CPU counterexample is retained. */
__attribute__((optnone))
void native_gui_event_Convert(native_addr32 queue,int flags)
{
    /* Factory event+4/+24 can contain prior stack data. Zero is an explicit
     * deterministic C correction, including the public mouse-move wParam
     * difference, rather than an attempt to read an uninitialized C object. */
    NativeGuiInputEvent event;
    native_runtime_memset((unsigned)&event,0,28);
    if(!native_gui_event_Collect(flags,&event))return;
    if(event.type==2 && LIFE_WORD(0x23806d0)){
        int x=event.x;event.x=event.y;event.y=(int)(159u-(unsigned)x);
    }
    native_message message;
    native_runtime_memset((unsigned)&message,0,28);
    message.time=LIFE_WORD(0x2293718);
    message.x=event.x;message.y=event.y;
    if(event.type==4){
        message.window=native_gui_event_AlarmValue();message.message=0x7f5;
        message.wp=event.state;
    }else if(event.type==0){
        message.message=0x143;message.wp=event.time;
    }else if(event.type==1){
        message.wp=(unsigned)event.x;message.lp=(unsigned)event.y;
        if(event.action==1)message.message=0x10;
        else if(event.action==2)message.message=0x12;
        if(!LIFE_WORD(0x22931dc) && !LIFE_WORD(0x22931e8) && !LIFE_WORD(0x22931ec))return;
    }else if(event.type==2){
        message.wp=event.buttons;
        if(event.action==1)message.message=1;
        else if(event.action==0)message.message=4;
        else if(event.action==2)message.message=2;
        message.lp=(unsigned short)event.x|((unsigned)(unsigned short)event.y<<16);
    }else if(event.type==3){
        message.message=0x7fb;message.lp=event.time;
    }else return;
    native_gui_event_Enqueue(queue,&message);
}

EVENT_FN(native_gui_event_PollTimer)
unsigned native_gui_event_PollTimer(void)
{
    unsigned pattern=0;
    native_ros_twai_flg(&pattern,1,0x111,2,0);
    if(pattern&0x100){
        native_ros_clr_flg(1,0x11);
        LIFE_WORD(0x2293718)+=10;LIFE_WORD(0x2293138)|=0x20000000;
    }
    return 1;
}
EVENT_FN(native_gui_event_AlarmValue)
unsigned native_gui_event_AlarmValue(void){return LIFE_WORD(0x22f8e38);}

EVENT_FN(native_gui_lifecycle_AcquireEvents)
void native_gui_lifecycle_AcquireEvents(struct T_MSG_MsgQueue *queue,unsigned is_return)
{
    int flags=LIFE_INPUT->WaitEvent(is_return);
    native_gui_event_PollTimer();native_gui_event_Convert((unsigned)queue,flags);
}
