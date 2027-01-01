/* SPDX-License-Identifier: Apache-2.0
 * Factory timer registration, activation and query policy, expressed in C.
 * The only assembly is the shared service PSR/RETI calling convention.
 */
#include "native_ros_registry.h"
#include "native_ros_timer.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))
#define INLINE static __attribute__((always_inline)) inline

native_ros_link *native_ros_callback_insert(native_ros_link*);

/* Re-read input and clock after stores/calls as the factory does. Callers
 * may alias SYSTIME with record fields; caching a period changes behavior.
 */
INLINE void relative_deadline(volatile native_ros_callback *cb,
                              volatile native_ros_time *time)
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
                            volatile native_ros_time *time)
{
    if(id<=0 || id>ROS_CYCHNDR_NUM)return ROS_TIMER_E_PAR;
    if((native_addr32)time==ROS_TIMER_NADR){
        volatile native_ros_callback *cb=native_ros_define_cyclic_root+id;
        cb->flags=ROS_HNDR_NONE;native_ros_queue_remove((native_ros_link*)cb);return 0;
    }
    if((!time->epoch && !time->tick) || action>ROS_TCY_ON)return ROS_TIMER_E_PAR;
    volatile native_ros_callback *cb=native_ros_define_cyclic_root+id;
    cb->handler=handler;cb->enabled=action;
    cb->period_epoch=time->epoch;cb->period_tick=time->tick;cb->flags=ROS_HNDR_CYC;
    native_ros_queue_remove((native_ros_link*)cb);
    relative_deadline(cb,time);native_ros_callback_insert((native_ros_link*)cb);
    return 0;
}
BODY(native_ros_act_cyc)
int native_ros_act_cyc_body(int id,unsigned action)
{
    if(id<=0 || id>ROS_CYCHNDR_NUM || action>(ROS_TCY_ON|ROS_TCY_INI))return ROS_TIMER_E_PAR;
    volatile native_ros_callback *cb=native_ros_activate_cyclic_root+id;
    if(cb->flags!=ROS_HNDR_CYC)return ROS_TIMER_E_NOEXS;
    if(action&ROS_TCY_INI){
        native_ros_queue_remove((native_ros_link*)cb);
        rearm_cyclic(cb);native_ros_callback_insert((native_ros_link*)cb);
    }
    cb->enabled=action&~(unsigned)ROS_TCY_INI;return 0;
}
BODY(native_ros_def_alm)
int native_ros_def_alm_body(int id,native_addr32 handler,unsigned mode,
                            volatile native_ros_time *time)
{
    if(id<=0 || id>ROS_ALMHNDR_NUM)return ROS_TIMER_E_PAR;
    if((native_addr32)time==ROS_TIMER_NADR){
        volatile native_ros_callback *cb=native_ros_define_alarm_root+id;
        cb->flags=ROS_HNDR_NONE;native_ros_queue_remove((native_ros_link*)cb);return 0;
    }
    if(mode>ROS_TTM_REL)return ROS_TIMER_E_PAR;
    if(mode==ROS_TTM_ABS){
        short epoch=(short)time->epoch,current=(short)native_ros_tick_epoch;
        if(epoch<current || (epoch==current && time->tick<native_ros_tick))return ROS_TIMER_E_PAR;
    }
    if(mode==ROS_TTM_REL && (short)time->epoch<0)return ROS_TIMER_E_PAR;
    volatile native_ros_callback *cb=native_ros_define_alarm_root+id;
    cb->handler=handler;cb->mode=mode;
    cb->period_epoch=time->epoch;cb->period_tick=time->tick;cb->flags=ROS_HNDR_ALM;
    native_ros_queue_remove((native_ros_link*)cb);
    if(mode==ROS_TTM_ABS){cb->deadline_epoch=time->epoch;cb->deadline=time->tick;}
    else relative_deadline(cb,time);
    native_ros_callback_insert((native_ros_link*)cb);return 0;
}
INLINE void query_remaining(volatile native_ros_time *time,volatile native_ros_callback *cb)
{
    time->tick=cb->deadline-native_ros_tick;
    unsigned epoch=(unsigned)(native_u16)cb->deadline_epoch-native_ros_tick_epoch;
    time->epoch=(native_u16)epoch;
    if(cb->deadline<native_ros_tick)time->epoch=(native_u16)(epoch-1);
}
BODY(native_ros_ref_cyc)
int native_ros_ref_cyc_body(volatile timer_cyclic_status *status,int id)
{
    if(id<=0 || id>ROS_CYCHNDR_NUM)return ROS_TIMER_E_PAR;
    volatile native_ros_callback *cb=native_ros_query_cyclic_root+id;
    if(cb->flags!=ROS_HNDR_CYC)return ROS_TIMER_E_NOEXS;
    query_remaining(&status->left,cb);status->enabled=cb->enabled;return 0;
}
BODY(native_ros_ref_alm)
int native_ros_ref_alm_body(volatile native_ros_time *time,int id)
{
    if(id<=0 || id>ROS_ALMHNDR_NUM)return ROS_TIMER_E_PAR;
    volatile native_ros_callback *cb=native_ros_query_alarm_root+id;
    if(cb->flags!=ROS_HNDR_ALM)return ROS_TIMER_E_NOEXS;
    query_remaining(time,cb);return 0;
}
FN(native_ros_vchk_timer)
int native_ros_vchk_timer(void)
{ return native_ros_timer_queue.next!=(native_ros_link*)&native_ros_timer_queue; }
FN(native_ros_get_ver)
int native_ros_get_ver(volatile timer_version *version)
{
    if(!version)return ROS_TIMER_E_PAR;
    version->maker=0;version->id=0x91;version->spver=0x5302;
    version->prver=0x100;version->prno[0]=0;version->prno[1]=0;
    version->prno[2]=0;version->prno[3]=0;version->cpu=0;
    version->var=0x8000;return 0;
}
ROS_SERVICE(native_ros_def_cyc,(id,handler,action,time),int id,native_addr32 handler,unsigned action,volatile native_ros_time *time)
ROS_SERVICE(native_ros_act_cyc,(id,action),int id,unsigned action)
ROS_SERVICE(native_ros_def_alm,(id,handler,mode,time),int id,native_addr32 handler,unsigned mode,volatile native_ros_time *time)
ROS_SERVICE(native_ros_ref_cyc,(status,id),volatile timer_cyclic_status *status,int id)
ROS_SERVICE(native_ros_ref_alm,(time,id),volatile native_ros_time *time,int id)
