/* Test application only. Real ROS tasks supply a SOFTWARE input boundary at
 * the IRQ-owned raw ADC packet. This does not model ADC/MMIO/physical IRQs. */
#include "ime_application.c"
#include "native_pen_recognition.h"
#include "native_pen_model.h"
void native_ros_sys_ini(void);
void native_ros_sys_clk(void);
int native_ros_rot_rdq(int);
int native_ros_set_flg(int,unsigned);
int native_gui_TranslateMessage(native_message*);
/* Test CPU boundary: quiesce asynchronous physical device IRQs while the
 * separately disclosed software packet/clock producer supplies the inputs.
 * Scheduler frames and all wait results are still made by the real C APIs. */
__attribute__((naked,noinline)) static void mask_async_device_irqs(void)
{__asm__ volatile("ld.w %r4, %psr\nand %r4, -17\nld.w %psr, %r4\nret\n");}
static void quiesce_input_controller(void)
{
    /* Test hardware domain: ICU enable bytes70..77 off, factors80..87
     * acknowledged. Native GUI/RawEvent uses the same byte registers. */
    for(unsigned i=0;i<8;++i){
        *(volatile unsigned char*)(0x40270u+i)=0;
        *(volatile unsigned char*)(0x40280u+i)=255;
    }
    /* Native RawEvent re-enables timer3B/bit40. Stop its PRUN source in this
     * software-only input domain, and stop competing physical ADC conversion. */
    *(volatile unsigned char*)0x4819eu&=254;
    *(volatile unsigned char*)0x40244u=0x10;
}
static void sample(unsigned at)
{
    static const unsigned short samples64[][3]={
        {90,175,1},{95,180,2},{100,185,2},{105,190,2},
        {110,195,2},{115,200,2},{120,205,2},{120,205,3}};
    static const unsigned short samples128[][3]={
        {40,80,1},{45,85,2},{50,90,2},{55,95,2},
        {60,100,2},{65,105,2},{70,110,2},{70,110,3}};
    const unsigned short *p=state[28]==64?samples64[at]:samples128[at];
    *(volatile unsigned char*)0x229230du=(unsigned char)p[2];
    *(volatile unsigned short*)0x229230eu=(unsigned short)(p[0]+920);
    *(volatile unsigned short*)0x2292310u=(unsigned short)(1120-p[1]);
    state[12]=at;
}
__attribute__((used,noinline,noreturn)) void ime_test_task_finished(void)
{for(;;){}}
static void consumer(int start)
{
    mask_async_device_irqs();sample(0);
    state[10]=(unsigned)start;state[13]=ime_test_open((int)state[28]);
    native_pen_SetWord5fbc(0);
    quiesce_input_controller();mask_async_device_irqs();sample(0);
    unsigned x=state[28]==64?90:40,y=state[28]==64?175:80;
    /* Real desktop dispatch invokes the registered typed MouseHook. */
    state[14]=(unsigned)native_gui_SendMessage(0,1,0,x|(y<<16));
    quiesce_input_controller();mask_async_device_irqs();
    native_message message;
    for(unsigned i=0;i<150;++i){
        state[15]=(unsigned)native_gui_GetMessage(&message,state[0]);
        unsigned sentinel=message.window==state[0]&&message.message==0x7fd;
        native_gui_TranslateMessage(&message);native_gui_DispatchMessage(&message);
        ++state[16];if(sentinel)break;
    }
    state[17]=ime_test_text();state[18]=*(volatile unsigned*)0x2306fdcu;
    state[19]=*(volatile unsigned short*)0x2306fe0u;
    native_gui_messagebox_CloseIME();
    ime_test_cleanup();native_gui_TerminateGUI();native_pen_UnloadFile();
    state[20]=1;native_ros_ext_tsk();
    state[21]=1;ime_test_task_finished();
}
static void producer(int start)
{
    mask_async_device_irqs();state[22]=(unsigned)start;
    for(unsigned i=1;i<8;++i){sample(i);state[23]=(unsigned)native_ros_set_flg(1,1);++state[24];}
    /* Real clock expiry and ready-queue rotation; no fabricated wait return. */
    for(unsigned i=0;i<64&&!state[20];++i){native_ros_sys_clk();native_ros_rot_rdq(0);++state[25];}
    state[26]=state[20];ime_test_task_finished();
}
__attribute__((used,noinline)) unsigned ime_test_task_prepare(int mode)
{
    state[28]=(unsigned)mode;
    *(volatile unsigned short*)0x3fccu=1000;
    *(volatile unsigned short*)0x3fceu=1000;
    *(volatile unsigned*)0x3fd0u=0x3f800000u;
    *(volatile unsigned*)0x3fd4u=0x3f800000u;
    sample(0);native_ros_sys_ini();quiesce_input_controller();
    int a=native_ros_vcre_tsk(7,consumer,1,0x27a0000u);
    int b=native_ros_vcre_tsk(8,producer,2,0x27b0000u);
    int c=native_ros_sta_tsk(7,0x7311);
    int d=native_ros_sta_tsk(8,0x8422);
    state[29]=(unsigned)(a|b|c|d);return state[29];
}
