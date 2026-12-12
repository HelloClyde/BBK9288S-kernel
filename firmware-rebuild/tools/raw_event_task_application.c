/* Test application only. Real ROS tasks and a software flag/clock producer.
 * Physical IRQs are quiesced for this explicitly software-only input domain. */
#include "native_gui_raw_event.h"
#include "native_subsystems.h"
void native_ros_sys_ini(void);
void native_ros_sys_clk(void);
int native_ros_set_flg(int,unsigned);
int native_ros_rot_rdq(int);
static volatile unsigned *const state=(volatile unsigned*)0x270b000u;
/* This test CPU boundary only disables asynchronous device interrupt delivery.
 * All ordinary task/flag/wait/schedule/timeout behavior remains actual C. */
__attribute__((naked,noinline)) static void mask_physical_irqs(void)
{__asm__ volatile("ld.w %r4, %psr\nand %r4, -17\nld.w %psr, %r4\nret\n");}
static void quiesce_sources(void)
{
    for(unsigned i=0;i<8;++i){
        *(volatile unsigned char*)(0x40270u+i)=0;
        *(volatile unsigned char*)(0x40280u+i)=255;
    }
    *(volatile unsigned char*)0x4819eu&=254;
    *(volatile unsigned char*)0x40244u=0x10;
}
__attribute__((used,noinline,noreturn)) void raw_event_test_finished(void)
{for(;;){}}
static void consumer(int start)
{
    mask_physical_irqs();state[5]=(unsigned)start;state[6]=1;
    if(state[2])state[7]=(unsigned)native_ros_set_flg(1,state[0]);
    state[8]=native_gui_event_WaitRawEvent(state[1]);
    state[9]=1;native_ros_ext_tsk();state[10]=1;
    raw_event_test_finished();
}
static void producer(int start)
{
    mask_physical_irqs();state[11]=(unsigned)start;state[12]=state[6];
    if(!state[9]&&state[0]){
        state[13]=(unsigned)native_ros_set_flg(1,state[0]);++state[14];
    }
    for(unsigned i=0;i<16&&!state[9];++i){native_ros_sys_clk();native_ros_rot_rdq(0);++state[15];}
    state[16]=state[9];raw_event_test_finished();
}
_Static_assert(__builtin_types_compatible_p(__typeof__(&consumer),void(*)(int)),"actual ROS task callback");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_ros_vcre_tsk),int(*)(int,void(*)(int),int,unsigned)),"selected ROS typed create ABI");
__attribute__((used,noinline)) unsigned raw_event_test_prepare(unsigned flags,unsigned can_return,unsigned preset)
{
    for(unsigned i=0;i<32;++i)state[i]=0;
    state[0]=flags;state[1]=can_return;state[2]=preset;
    native_ros_sys_ini();quiesce_sources();
    *(volatile unsigned char*)0x22681fbu=0;
    int a=native_ros_vcre_tsk(7,consumer,1,0x27a0000u);
    int b=native_ros_vcre_tsk(8,producer,2,0x27b0000u);
    int c=native_ros_sta_tsk(7,0x7311);
    int d=native_ros_sta_tsk(8,0x8422);
    state[3]=(unsigned)(a|b|c|d);return state[3];
}
