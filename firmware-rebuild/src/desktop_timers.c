/* GUI timer records and the queue's sixteen pending timer slots. */
#include "desktop_abi.h"
#include "native_window_fields.h"
#include "native_gui_queue.h"
/* Keep the exact sixteen slot bits as actual word loads. The pinned C33
 * backend folds ~(1u << slot) into RL with wrong counts above8. */
static const u32 timer_slot_bits[QUEUE_TIMER_SLOTS]={1,2,4,8,16,32,64,128,256,512,1024,2048,4096,8192,16384,32768};
static inline u32 timer_bit(unsigned slot){return ((const volatile u32*)timer_slot_bits)[slot];}

static __attribute__((noinline)) u32 timer_queue(u32 window)
{
    u32 queue=GUI_WINDOW_WORD(window,link.main.queue);int kind=KIND(window);
    if(kind==DESKTOP_MAIN_KIND)return queue;if(kind==DESKTOP_CONTROL_KIND)return GUI_WINDOW_WORD(GUI_WINDOW_WORD(window,owner),link.main.queue);return 0;
}
FN(native_gui_desk_IsTimerInstalled)
unsigned native_gui_desk_IsTimerInstalled(u32 window,unsigned id)
{
    for(unsigned i=0;i<QUEUE_TIMER_SLOTS;++i){volatile GuiTimer *timer=native_gui_desk_timers[i];if(timer && timer->window==window && timer->id==id)return 1;}
    return 0;
}
FN(native_gui_GetTickCount)
unsigned native_gui_GetTickCount(void){return native_gui_desk_tick_now;}
FN(native_gui_desk_SetTimer)
unsigned native_gui_desk_SetTimer(u32 window,unsigned id,int interval)
{
    volatile native_gui_queue_fields *queue=(volatile native_gui_queue_fields *)timer_queue(window);
    if(KIND(window)!=DESKTOP_MAIN_KIND && KIND(window)!=DESKTOP_CONTROL_KIND)return 0;
    unsigned slot;
    for(slot=0;slot<QUEUE_TIMER_SLOTS;++slot)if(queue->free_timer_slots&timer_bit(slot))break;
    if(slot==QUEUE_TIMER_SLOTS)return 0;
    for(unsigned i=0;i<QUEUE_TIMER_SLOTS;++i){volatile GuiTimer *timer=native_gui_desk_timers[i];
        if(timer && timer->window==window && timer->id==id)return 0;}
    unsigned index;for(index=0;index<QUEUE_TIMER_SLOTS;++index)if(!native_gui_desk_timers[index])break;
    if(index==QUEUE_TIMER_SLOTS)return 0;
    volatile GuiTimer *timer=(volatile GuiTimer *)native_runtime_malloc(sizeof(GuiTimer));
    native_gui_desk_timers[index]=timer;if(!timer)return 0;
    native_gui_desk_timers[index]->interval=(u32)interval;native_gui_desk_timers[index]->window=window;
    native_gui_desk_timers[index]->id=id;native_gui_desk_timers[index]->elapsed=0;
    queue->timer_windows[slot]=window;queue->timer_ids[slot]=id;
    queue->free_timer_slots=(unsigned short)(queue->free_timer_slots&~timer_bit(slot));return 1;
}
FN(native_gui_desk_KillTimer)
unsigned native_gui_desk_KillTimer(u32 window,unsigned id)
{
    volatile native_gui_queue_fields *queue=(volatile native_gui_queue_fields *)timer_queue(window);
    if(KIND(window)!=DESKTOP_MAIN_KIND && KIND(window)!=DESKTOP_CONTROL_KIND)return 0;
    unsigned slot;for(slot=0;slot<QUEUE_TIMER_SLOTS;++slot)if(queue->timer_ids[slot]==id && queue->timer_windows[slot]==window)break;
    if(slot==QUEUE_TIMER_SLOTS)return 0;
    unsigned index;
    for(index=0;index<QUEUE_TIMER_SLOTS;++index){volatile GuiTimer *timer=native_gui_desk_timers[index];
        if(timer && timer->window==window && timer->id==id)break;}
    if(index==QUEUE_TIMER_SLOTS)return 0;
    volatile GuiTimer *timer=native_gui_desk_timers[index];native_gui_desk_timers[index]=0;native_runtime_free((u32)timer);
    unsigned bit=timer_bit(slot);queue->free_timer_slots=(unsigned short)(queue->free_timer_slots|bit);
    unsigned flags=queue->flags;if(flags&bit)queue->flags=flags&~bit;return 1;
}
FN(native_gui_desk_ResetTimer)
unsigned native_gui_desk_ResetTimer(u32 window,unsigned id,int interval)
{
    for(unsigned i=0;i<QUEUE_TIMER_SLOTS;++i){/* Empty entries still probe the low internal RAM words. */
        u32 timer=(u32)native_gui_desk_timers[i];
        if(W32(timer,offsetof(GuiTimer,window))==window &&
           W32(timer,offsetof(GuiTimer,id))==id){
            W32(timer,offsetof(GuiTimer,interval))=(u32)interval;
            W32(native_gui_desk_timers[i],offsetof(GuiTimer,elapsed))=0;
            return 1;
        }
    }
    return 0;
}
FN(native_gui_desk_AdvanceTimers)
void native_gui_desk_AdvanceTimers(unsigned delta)
{
    for(unsigned index=0;index<QUEUE_TIMER_SLOTS;++index){
        volatile GuiTimer *timer=native_gui_desk_timers[index];if(!timer)continue;
        timer->elapsed=timer->elapsed+delta;timer=native_gui_desk_timers[index];
        if((int)timer->elapsed<(int)timer->interval)continue;
        u32 window=timer->window;
        volatile native_gui_queue_fields *queue=(volatile native_gui_queue_fields *)GUI_WINDOW_WORD(window,link.main.queue);
        int kind=KIND(window);
        if(kind!=DESKTOP_MAIN_KIND){if(kind!=DESKTOP_CONTROL_KIND)return;queue=(volatile native_gui_queue_fields *)GUI_WINDOW_WORD(GUI_WINDOW_WORD(window,owner),link.main.queue);}
        unsigned slot;
        for(slot=0;slot<QUEUE_TIMER_SLOTS;++slot){timer=native_gui_desk_timers[index];
            if(queue->timer_ids[slot]==timer->id && queue->timer_windows[slot]==timer->window)break;}
        if(slot!=QUEUE_TIMER_SLOTS){
            if(!native_gui_desk_timer_gate && (int)queue->timer_ids[slot]<=9)continue;
            queue->flags=queue->flags|timer_bit(slot);
        }
        native_gui_desk_timers[index]->elapsed=0;
    }
}

/* Existing GUI initialization owns all writes, including cold startup. */
__attribute__((used,aligned(4),section(".bss.native_gui_desk_timers")))
__typeof__(native_gui_desk_timers) native_gui_desk_timers;
_Static_assert(sizeof(native_gui_desk_timers)==64,"native_gui_desk_timers RAM extent");

__attribute__((used,aligned(1),section(".bss.native_gui_desk_timer_gate")))
__typeof__(native_gui_desk_timer_gate) native_gui_desk_timer_gate;
_Static_assert(sizeof(native_gui_desk_timer_gate)==1,"native_gui_desk_timer_gate RAM extent");
