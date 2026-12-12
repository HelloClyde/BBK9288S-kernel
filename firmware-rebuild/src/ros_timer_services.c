/* SPDX-License-Identifier: Apache-2.0
 * Factory timer registration, activation and query policy, expressed in C.
 * The only assembly is the shared service PSR/RETI calling convention.
 */
#include "native_ros_irq.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))
#define INLINE static __attribute__((always_inline)) inline
#define SERVICE(n,...) \
 FN(n) __attribute__((naked)) int n(__VA_ARGS__) { \
 __asm__ volatile("ld.w %r4, %psr\nsub %sp, 1\nld.w [%sp+0], %r4\n" \
 "ext 3\nand %r4, -1\next 28\nor %r4, 0\nld.w %psr, %r4\ncall " #n "_body\nreti\n"); }

typedef struct native_ros_time { native_u16 epoch,padding; native_u32 tick; } timer_time;
typedef struct { timer_time left; native_u32 enabled; } timer_cyclic_status;
typedef struct native_ros_version { native_u16 field[10]; } timer_version;
_Static_assert(sizeof(timer_time)==8,"ROS SYSTIME ABI");
_Static_assert(sizeof(timer_cyclic_status)==12,"ROS cyclic query ABI");
extern volatile native_ros_callback *const native_ros_define_cyclic_root;
extern volatile native_ros_callback *const native_ros_activate_cyclic_root;
extern volatile native_ros_callback *const native_ros_define_alarm_root;
extern volatile native_ros_callback *const native_ros_query_cyclic_root;
extern volatile native_ros_callback *const native_ros_query_alarm_root;
native_ros_link *native_ros_callback_insert(native_ros_link*);

/* Re-read input and clock after stores/calls as the factory does. Callers
 * may alias SYSTIME with record fields; caching a period changes behavior.
 */
INLINE void relative_deadline(volatile native_ros_callback *cb,
                              volatile timer_time *time)
{
    unsigned epoch=(unsigned)native_ros_tick_epoch+time->epoch;
    cb->deadline_epoch=(native_u16)epoch;
    unsigned now=native_ros_tick,delta=time->tick;
    if(now+delta<now)cb->deadline_epoch=(native_u16)(epoch+1);
    cb->deadline=native_ros_tick+time->tick;
}
INLINE void rearm_cyclic(volatile native_ros_callback *cb)
{
    unsigned epoch=(unsigned)native_ros_tick_epoch+cb->period_epoch;
    cb->deadline_epoch=(native_u16)epoch;
    unsigned now=native_ros_tick,delta=cb->period_tick;
    if(now+delta<now)cb->deadline_epoch=(native_u16)(epoch+1);
    cb->deadline=native_ros_tick+cb->period_tick;
}
BODY(native_ros_def_cyc)
int native_ros_def_cyc_body(int id,native_addr32 handler,unsigned action,
                            volatile timer_time *time)
{
    if(id<=0 || id>8)return -33;
    if((native_addr32)time==0xffffffffu){
        volatile native_ros_callback *cb=native_ros_define_cyclic_root+id;
        cb->flags=0;native_ros_queue_remove((native_ros_link*)cb);return 0;
    }
    if((!time->epoch && !time->tick) || action>1)return -33;
    volatile native_ros_callback *cb=native_ros_define_cyclic_root+id;
    cb->handler=handler;cb->enabled=action;
    cb->period_epoch=time->epoch;cb->period_tick=time->tick;cb->flags=1;
    native_ros_queue_remove((native_ros_link*)cb);
    relative_deadline(cb,time);native_ros_callback_insert((native_ros_link*)cb);
    return 0;
}
BODY(native_ros_act_cyc)
int native_ros_act_cyc_body(int id,unsigned action)
{
    if(id<=0 || id>8 || action>3)return -33;
    volatile native_ros_callback *cb=native_ros_activate_cyclic_root+id;
    if(cb->flags!=1)return -52;
    if(action&2){
        native_ros_queue_remove((native_ros_link*)cb);
        rearm_cyclic(cb);native_ros_callback_insert((native_ros_link*)cb);
    }
    cb->enabled=action&~2u;return 0;
}
BODY(native_ros_def_alm)
int native_ros_def_alm_body(int id,native_addr32 handler,unsigned mode,
                            volatile timer_time *time)
{
    if(id<=0 || id>8)return -33;
    if((native_addr32)time==0xffffffffu){
        volatile native_ros_callback *cb=native_ros_define_alarm_root+id;
        cb->flags=0;native_ros_queue_remove((native_ros_link*)cb);return 0;
    }
    if(mode>1)return -33;
    if(!mode){
        short epoch=(short)time->epoch,current=(short)native_ros_tick_epoch;
        if(epoch<current || (epoch==current && time->tick<native_ros_tick))return -33;
    }
    if(mode==1 && (short)time->epoch<0)return -33;
    volatile native_ros_callback *cb=native_ros_define_alarm_root+id;
    cb->handler=handler;cb->mode=mode;
    cb->period_epoch=time->epoch;cb->period_tick=time->tick;cb->flags=2;
    native_ros_queue_remove((native_ros_link*)cb);
    if(!mode){cb->deadline_epoch=time->epoch;cb->deadline=time->tick;}
    else relative_deadline(cb,time);
    native_ros_callback_insert((native_ros_link*)cb);return 0;
}
INLINE void query_remaining(volatile timer_time *time,volatile native_ros_callback *cb)
{
    time->tick=cb->deadline-native_ros_tick;
    unsigned epoch=(unsigned)(native_u16)cb->deadline_epoch-native_ros_tick_epoch;
    time->epoch=(native_u16)epoch;
    if(cb->deadline<native_ros_tick)time->epoch=(native_u16)(epoch-1);
}
BODY(native_ros_ref_cyc)
int native_ros_ref_cyc_body(volatile timer_cyclic_status *status,int id)
{
    if(id<=0 || id>8)return -33;
    volatile native_ros_callback *cb=native_ros_query_cyclic_root+id;
    if(cb->flags!=1)return -52;
    query_remaining(&status->left,cb);status->enabled=cb->enabled;return 0;
}
BODY(native_ros_ref_alm)
int native_ros_ref_alm_body(volatile timer_time *time,int id)
{
    if(id<=0 || id>8)return -33;
    volatile native_ros_callback *cb=native_ros_query_alarm_root+id;
    if(cb->flags!=2)return -52;
    query_remaining(time,cb);return 0;
}
FN(native_ros_vchk_timer)
int native_ros_vchk_timer(void)
{ return native_ros_timer_queue.next!=(native_ros_link*)&native_ros_timer_queue; }
FN(native_ros_get_ver)
int native_ros_get_ver(volatile timer_version *version)
{
    if(!version)return -33;
    version->field[0]=0;version->field[1]=0x91;version->field[2]=0x5302;
    version->field[3]=0x100;version->field[4]=0;version->field[5]=0;
    version->field[6]=0;version->field[7]=0;version->field[8]=0;
    version->field[9]=0x8000;return 0;
}
SERVICE(native_ros_def_cyc,int id,native_addr32 handler,unsigned action,volatile timer_time *time)
SERVICE(native_ros_act_cyc,int id,unsigned action)
SERVICE(native_ros_def_alm,int id,native_addr32 handler,unsigned mode,volatile timer_time *time)
SERVICE(native_ros_ref_cyc,volatile timer_cyclic_status *status,int id)
SERVICE(native_ros_ref_alm,volatile timer_time *time,int id)
