/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_queue_state.h"
#include "native_desktop_messages.h"
#include "native_gui_control_messages.h"
#include "native_retained_ram.h"
#include "native_screen_layout.h"
#include "native_pointer_state.h"
#include "native_service_ram.h"
#include "native_gui_core_resources.h"
#include "gui_event_internal.h"
#include "desktop_abi.h"

EVENT_FN(native_gui_event_Enqueue)
unsigned native_gui_event_Enqueue(native_addr32 queue,const native_message *message)
{
    volatile native_gui_queue_fields *q=(volatile native_gui_queue_fields*)queue;
    int next=(int)native_runtime_signed_remainder((unsigned)q->write_index+1,(unsigned)q->capacity);
    if(next==q->read_index)return 0;
    native_runtime_memcpy(q->ring+(unsigned)q->write_index*sizeof(*message),(unsigned)message,sizeof(*message));
    int index=(int)((unsigned)q->write_index+1);q->write_index=index;
    if(index>=q->capacity)q->write_index=0;
    q->flags|=QUEUE_POSTED;return 1;
}

EVENT_FN(native_gui_event_MouseState)
int native_gui_event_MouseState(int *x,int *y,unsigned *buttons)
{
    int xx=native_gui_input_driver_pointer->GetMouseX();native_gui_input_position.current_x=xx;*x=xx;
    int yy=native_gui_input_driver_pointer->GetMouseY();native_gui_input_position.current_y=yy;*y=yy;
    *buttons=(unsigned)native_gui_input_driver_pointer->GetMouseButton();
    if(native_gui_input_history.previous_x!=native_gui_input_position.current_x ||
       native_gui_input_position.previous_y!=native_gui_input_position.current_y){
        native_gui_input_history.previous_x=native_gui_input_position.current_x;
        native_gui_input_position.previous_y=native_gui_input_position.current_y;return 1;
    }
    return 0;
}

EVENT_FN(native_gui_event_Collect)
int native_gui_event_Collect(int flags,NativeGuiInputEvent *event)
{
    volatile NativeGuiInputEvent *cached=&native_gui_input_history.cached;
    if(flags&BBK_IAL_UART_RECEIVED){event->type=BBK_EVENT_UART;event->state=0;return 1;}
    if(flags&BBK_IAL_UART_SENT){event->type=BBK_EVENT_UART;event->state=1;return 1;}
    if(flags&BBK_IAL_ALARM){event->type=BBK_EVENT_ALARM;event->time=BBK_RETAINED_ADDR(alarm.time);return 1;}
    unsigned now=native_gui_desk_tick_now;
    if(flags==BBK_IAL_TIMEOUT){
        if(now<native_gui_input_repeat.next)return 0;
        native_gui_input_repeat.next=now+native_gui_input_repeat.interval;
        if(cached->type==BBK_EVENT_KEY && cached->action==BBK_INPUT_DOWN){
            native_runtime_memcpy((unsigned)event,(unsigned)cached,sizeof(*event));
            event->y|=BBK_KS_BUTTONS;return 1;
        }
        /* The collector also tests two cached action codes it never emits. */
        if(!(cached->type==BBK_EVENT_POINTER &&
             (cached->action==BBK_INPUT_DOWN || cached->action==16 || cached->action==256)))
            native_gui_input_repeat.next=native_gui_desk_tick_now+native_gui_input_repeat.delay;
        event->type=BBK_EVENT_TIMEOUT;event->time=native_gui_desk_tick_now;return 1;
    }
    native_gui_input_repeat.next=now+native_gui_input_repeat.delay;
    unsigned buttons=BBK_IAL_NONE;
    if(flags&BBK_IAL_POINTER){
        event->type=BBK_EVENT_POINTER;
        if(native_gui_event_MouseState(&event->x,&event->y,&buttons)){
            event->action=BBK_INPUT_MOVE;
            if(native_gui_input_history.previous_buttons==buttons)return 1;
        }else buttons=BBK_IAL_NONE;
        if(!(native_gui_input_history.previous_buttons&BBK_IAL_LEFT) && (buttons&BBK_IAL_LEFT)){event->action=BBK_INPUT_DOWN;goto mouse;}
        if((native_gui_input_history.previous_buttons&BBK_IAL_LEFT) && !(buttons&BBK_IAL_LEFT)){event->action=BBK_INPUT_UP;goto mouse;}
    }
    if(flags&BBK_IAL_KEY){
        event->type=BBK_EVENT_KEY;
        const signed char *keys=native_gui_input_driver_pointer->GetKeyboardState();
        volatile unsigned char *previous=native_gui_input_previous_keys;
        const signed char *translation=(const signed char*)GUI_STARTUP_TEXT(keys);
        unsigned char zero=0;
        for(unsigned i=0;i<BBK_GUI_KEY_COUNT;++i){
            if(!previous[i] && keys[i])event->action=BBK_INPUT_DOWN;
            else if(previous[i] && !keys[i])event->action=BBK_INPUT_UP;
            else{
                ((volatile unsigned char*)keys)[i]=zero;previous[i]=zero;continue;
            }
            event->x=translation[i+(native_gui_display_backend_active<<3)];
        }
        event->y=(int)native_gui_input_history.key_flags;
        native_runtime_memcpy((unsigned)native_gui_input_previous_keys,(unsigned)keys,BBK_GUI_KEY_COUNT);
        goto save;
    }
    cached->type=BBK_EVENT_TIMEOUT;return 0;
mouse:
    native_gui_input_repeat.mouse_flags&=~(unsigned)BBK_KS_BUTTONS;
    native_gui_input_history.previous_buttons=buttons;
    if(buttons&BBK_IAL_LEFT)native_gui_input_repeat.mouse_flags|=BBK_KS_LEFT;
    if(native_gui_input_history.previous_buttons&BBK_IAL_RIGHT)native_gui_input_repeat.mouse_flags|=BBK_KS_RIGHT;
    event->buttons=native_gui_input_repeat.mouse_flags;
save:
    native_runtime_memcpy((unsigned)cached,(unsigned)event,sizeof(*event));return 1;
}

/* The pinned backend schedules an address ADD between CMP and JREQ here at
 * -Oz, changing CCR and ignoring Collect's zero result. Keep this function
 * locally unoptimized; the machine/CPU counterexample is retained. */
__attribute__((optnone))
static void convert_event(native_addr32 queue,int flags,unsigned move_x)
{
    /* In stock code the UpdateMouse X destination and event.buttons
     * occupy the same stack word at SP-48 on consecutive calls. Collect
     * preserves it only on movement. Reproduce the observed result with
     * an explicit, initialized argument, before clamping or rotation. */
    NativeGuiInputEvent event;
    native_runtime_memset((unsigned)&event,0,sizeof(event));
    event.buttons=move_x;
    if(!native_gui_event_Collect(flags,&event))return;
    if(event.type==BBK_EVENT_POINTER && native_gui_display_backend_active){
        int x=event.x;event.x=event.y;event.y=(int)(159u-(unsigned)x);
    }
    native_message message;
    native_runtime_memset((unsigned)&message,0,sizeof(message));
    message.time=native_gui_desk_tick_now;
    message.x=event.x;message.y=event.y;
    if(event.type==BBK_EVENT_UART){
        message.window=native_gui_event_AlarmValue();message.message=BBK_EVENT_MSG_UART;
        message.wp=event.state;
    }else if(event.type==BBK_EVENT_TIMEOUT){
        message.message=DESK_MSG_TIMEOUT;message.wp=event.time;
    }else if(event.type==BBK_EVENT_KEY){
        message.wp=(unsigned)event.x;message.lp=(unsigned)event.y;
        if(event.action==BBK_INPUT_DOWN)message.message=BBK_MSG_KEYDOWN;
        else if(event.action==BBK_INPUT_UP)message.message=BBK_MSG_KEYUP;
        if(!native_gui_desk_active && !native_gui_desk_pinned && !native_gui_desk_menu)return;
    }else if(event.type==BBK_EVENT_POINTER){
        message.wp=event.buttons;
        if(event.action==BBK_INPUT_DOWN)message.message=DESK_MSG_LBUTTONDOWN;
        else if(event.action==BBK_INPUT_MOVE)message.message=DESK_MSG_MOUSEMOVE;
        else if(event.action==BBK_INPUT_UP)message.message=DESK_MSG_LBUTTONUP;
        message.lp=(unsigned short)event.x|((unsigned)(unsigned short)event.y<<16);
    }else if(event.type==BBK_EVENT_ALARM){
        message.message=BBK_EVENT_MSG_ALARM;message.lp=event.time;
    }else return;
    native_gui_event_Enqueue(queue,&message);
}

EVENT_FN(native_gui_event_Convert)
void native_gui_event_Convert(native_addr32 queue,int flags)
{
    /* A direct call has neither a preceding wait nor a fresh pointer. */
    convert_event(queue,flags,0);
}

EVENT_FN(native_gui_event_PollTimer)
unsigned native_gui_event_PollTimer(void)
{
    unsigned pattern=0;
    native_ros_twai_flg(&pattern,1,0x111,2,0);
    if(pattern&0x100){
        native_ros_clr_flg(1,0x11);
        native_gui_desk_tick_now+=10;native_gui_desktop_queue.flags|=QUEUE_TICK;
    }
    return 1;
}
EVENT_FN(native_gui_event_AlarmValue)
unsigned native_gui_event_AlarmValue(void){return native_uart_Owner;}

EVENT_FN(native_gui_lifecycle_AcquireEvents)
void native_gui_lifecycle_AcquireEvents(struct T_MSG_MsgQueue *queue,unsigned is_return)
{
    /* WaitEvent also returns BBK_IAL_POINTER for system notices. Only a
     * changed native sample while the button remains down is a candidate
     * for carrying X. A vertical drag may change only the second word. */
    int old_x=native_input_pointer_state.last_x,old_y=native_input_pointer_state.last_y;
    int live_x=native_gui_live_input.x,live_y=native_gui_live_input.y;
    int (*wait)(unsigned)=native_gui_input_driver_pointer->WaitEvent;
    int flags=wait(is_return);
    native_gui_event_PollTimer();
    if(flags==BBK_IAL_POINTER && wait==native_gui_ial_WaitEvent &&
       native_gui_input_history.previous_buttons==BBK_IAL_LEFT &&
       native_gui_live_input.buttons==BBK_IAL_LEFT){
        int x=native_input_pointer_state.last_x;
        /* Changing the input range can move the clamped position even
         * if the next calibrated hardware sample repeats the same X/Y. */
        if((unsigned)x<160 &&
           (x!=old_x || native_input_pointer_state.last_y!=old_y ||
            native_gui_live_input.x!=live_x || native_gui_live_input.y!=live_y)){
            convert_event((unsigned)queue,flags,(unsigned)x);
            return;
        }
    }
    native_gui_event_Convert((unsigned)queue,flags);
}

__attribute__((used,aligned(4),section(".bss.native_gui_input_position")))
__typeof__(native_gui_input_position) native_gui_input_position;
_Static_assert(sizeof(native_gui_input_position)==12,"native_gui_input_position extent");

__attribute__((used,aligned(4),section(".bss.native_gui_input_previous_keys")))
__typeof__(native_gui_input_previous_keys) native_gui_input_previous_keys;
_Static_assert(sizeof(native_gui_input_previous_keys)==9,"native_gui_input_previous_keys extent");

__attribute__((used,aligned(4),section(".bss.native_gui_input_repeat")))
__typeof__(native_gui_input_repeat) native_gui_input_repeat;
_Static_assert(sizeof(native_gui_input_repeat)==16,"native_gui_input_repeat extent");

__attribute__((used,aligned(4),section(".bss.native_gui_input_history")))
__typeof__(native_gui_input_history) native_gui_input_history;
_Static_assert(sizeof(native_gui_input_history)==40,"native_gui_input_history extent");
