/* GUI timer records and the queue's sixteen pending timer slots. */
#include "desktop_abi.h"
/* Keep the exact sixteen slot bits as actual word loads. The pinned C33
 * backend folds ~(1u << slot) into RL with wrong counts above8. */
static const u32 timer_slot_bits[16]={1,2,4,8,16,32,64,128,256,512,1024,2048,4096,8192,16384,32768};
static inline u32 timer_bit(unsigned slot){return ((const volatile u32*)timer_slot_bits)[slot];}

static __attribute__((noinline)) u32 timer_queue(u32 window)
{
    u32 queue=W32(window,220);int kind=KIND(window);
    if(kind==0x11)return queue;if(kind==0x12)return W32(W32(window,184),220);return 0;
}
FN(native_gui_desk_IsTimerInstalled)
unsigned native_gui_desk_IsTimerInstalled(u32 window,unsigned id)
{
    for(unsigned i=0;i<16;++i){u32 timer=native_gui_desk_timers[i];if(timer && W32(timer,0)==window && W32(timer,4)==id)return 1;}
    return 0;
}
FN(native_gui_GetTickCount)
unsigned native_gui_GetTickCount(void){return native_gui_desk_tick_now;}
FN(native_gui_desk_SetTimer)
unsigned native_gui_desk_SetTimer(u32 window,unsigned id,int interval)
{
    u32 queue=timer_queue(window);if(KIND(window)!=0x11 && KIND(window)!=0x12)return 0;
    unsigned slot;
    for(slot=0;slot<16;++slot)if(RAW16(queue+160)&timer_bit(slot))break;
    if(slot==16)return 0;
    for(unsigned i=0;i<16;++i){u32 timer=native_gui_desk_timers[i];
        if(timer && W32(timer,0)==window && W32(timer,4)==id)return 0;}
    unsigned index;for(index=0;index<16;++index)if(!native_gui_desk_timers[index])break;
    if(index==16)return 0;
    u32 timer=native_runtime_malloc(16);native_gui_desk_timers[index]=timer;if(!timer)return 0;
    W32(native_gui_desk_timers[index],8)=(u32)interval;W32(native_gui_desk_timers[index],0)=window;
    W32(native_gui_desk_timers[index],4)=id;W32(native_gui_desk_timers[index],12)=0;
    W32(queue,32+slot*4)=window;W32(queue,96+slot*4)=id;
    RAW16(queue+160)=(unsigned short)(RAW16(queue+160)&~timer_bit(slot));return 1;
}
FN(native_gui_desk_KillTimer)
unsigned native_gui_desk_KillTimer(u32 window,unsigned id)
{
    u32 queue=timer_queue(window);if(KIND(window)!=0x11 && KIND(window)!=0x12)return 0;
    unsigned slot;for(slot=0;slot<16;++slot)if(W32(queue,96+slot*4)==id && W32(queue,32+slot*4)==window)break;
    if(slot==16)return 0;
    unsigned index;
    for(index=0;index<16;++index){u32 timer=native_gui_desk_timers[index];
        if(timer && W32(timer,0)==window && W32(timer,4)==id)break;}
    if(index==16)return 0;
    u32 timer=native_gui_desk_timers[index];native_gui_desk_timers[index]=0;native_runtime_free(timer);
    unsigned bit=timer_bit(slot);RAW16(queue+160)=(unsigned short)(RAW16(queue+160)|bit);
    unsigned flags=W32(queue,0);if(flags&bit)W32(queue,0)=flags&~bit;return 1;
}
FN(native_gui_desk_ResetTimer)
unsigned native_gui_desk_ResetTimer(u32 window,unsigned id,int interval)
{
    for(unsigned i=0;i<16;++i){u32 timer=native_gui_desk_timers[i];
        if(W32(timer,0)==window && W32(timer,4)==id){W32(timer,8)=(u32)interval;W32(native_gui_desk_timers[i],12)=0;return 1;}}
    return 0;
}
FN(native_gui_desk_AdvanceTimers)
void native_gui_desk_AdvanceTimers(unsigned delta)
{
    for(unsigned index=0;index<16;++index){
        u32 timer=native_gui_desk_timers[index];if(!timer)continue;
        W32(timer,12)=W32(timer,12)+delta;timer=native_gui_desk_timers[index];
        if((int)W32(timer,12)<(int)W32(timer,8))continue;
        u32 window=W32(timer,0),queue=W32(window,220);int kind=KIND(window);
        if(kind!=0x11){if(kind!=0x12)return;queue=W32(W32(window,184),220);}
        unsigned slot;
        for(slot=0;slot<16;++slot){timer=native_gui_desk_timers[index];
            if(W32(queue,96+slot*4)==W32(timer,4) && W32(queue,32+slot*4)==W32(timer,0))break;}
        if(slot!=16){
            if(!native_gui_desk_timer_gate && (int)W32(queue,96+slot*4)<=9)continue;
            W32(queue,0)=W32(queue,0)|timer_bit(slot);
        }
        W32(native_gui_desk_timers[index],12)=0;
    }
}
