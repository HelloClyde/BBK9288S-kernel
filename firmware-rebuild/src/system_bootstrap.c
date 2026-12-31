/* SPDX-License-Identifier: Apache-2.0
 * Stock 20060802: cold reset and the restart path share the same CPU entry.
 * The old stack is discarded. R15 is the C33 absolute addressing base.
 */
#include "native_power_registers.h"
#include "native_boot_state.h"
#include "native_boot_tasks.h"
#include "native_ros_task_contract.h"
#include "native_gui_boot.h"
#include "native_runtime.h"
#include "native_runtime_console.h"

void native_system_MaskInterrupts(void);
void native_ros_sys_ini(void);
void native_ros_sys_sta(void);
void native_usb_init(void);
void native_input_EnterIdleHalt2(void);
__attribute__((noreturn)) void native_audio_Worker(void);
__attribute__((noreturn)) void native_usb_task(void);
__attribute__((noreturn)) void native_runtime_StopForever(void);

/* Preserve the incoming R0 and disable interrupts before changing SP.
 * The compiler supplies PUSHN R0. Reserve R15 until the IE mask is
 * installed and R0 is restored. Without that clobber the stack constant
 * may be loaded with interrupts still enabled. Both constants are C
 * values. The two final EXT words and R15 clear stay together to preserve
 * the original reset sequence. Linker assertions require
 * the adjacent C body to begin immediately after the final R15 write.
 * The exact linked sequence is checked before either image can pass. */
#include "native_cpu_ie.h"
#include "native_iram_layout.h"
__attribute__((used,noinline,noreturn,section(".c_native_system_ResetEntry")))
void native_system_ResetEntry(void)
{
    register unsigned psr __asm__("r0");
    __asm__ volatile("ld.w %0, %%psr" : "=r"(psr) :: "memory");
    psr&=~C33_PSR_IE;
    __asm__ volatile("ld.w %%psr, %0\npopn %%r0" :: "r"(psr) : "r15","memory","cc");
    register unsigned stack_top __asm__("r15")=BBK_IRAM_SYSTEM_SP;
    __asm__ volatile("ld.w %%sp, %0" :: "r"(stack_top) : "memory");
    register unsigned reset_status __asm__("r15")=0;
    __asm__ volatile("ld.w %%psr, %0\next 0\next 0\nld.w %%r15, 0"
                     :: "r"(reset_status) : "memory","cc");
    __builtin_unreachable();
}

BOOT_FN(native_system_CopyBootstrap)
void native_system_CopyBootstrap(unsigned target,unsigned source,int length)
{
    /* 02004768 always performs the first byte transfer. The reset call
     * copies 334 bytes including two low-address providers to IRAM. */
    do {
        BOOT_B(target)=BOOT_B(source);
        ++target;
        ++source;
        if(length<=1)break;
        --length;
    } while(1);
}

BOOT_FN(native_system_ResetConsoleInput)
void native_system_ResetConsoleInput(void)
{
    BOOT_INPUT.eof=0;
    BOOT_INPUT.input.payload.count=0;
}

__attribute__((used)) C33_IE_LEAF(native_system_UnmaskInterrupts,1)

BOOT_FN(native_system_IdleTask)
__attribute__((noreturn)) void native_system_IdleTask(int start_code)
{
    (void)start_code;
    for(;;){
        /* These are the original pipeline delays around the IRAM service. */
        __asm__ volatile("nop\nnop\nnop\nnop\nnop\n" ::: "memory");
        native_input_EnterIdleHalt2();
        __asm__ volatile("nop\nnop\nnop\nnop\nnop\nnop\n" ::: "memory");
    }
}

/* ROS converts the priority to a zero-based ready queue index.
 * At first dispatch all four initial contexts must coexist. These checks
 * cover only the saved frames, not later task or interrupt stack use. */
enum {
    BOOT_AUDIO_PRIORITY = 5, BOOT_GUI_PRIORITY = 6,
    BOOT_USB_PRIORITY = 7, BOOT_IDLE_PRIORITY = 8
};
_Static_assert(0 < BOOT_GUI_TASK && BOOT_GUI_TASK < BOOT_USB_TASK &&
               BOOT_USB_TASK < BOOT_AUDIO_TASK && BOOT_AUDIO_TASK < BOOT_IDLE_TASK &&
               BOOT_IDLE_TASK <= ROS_TASK_LIMIT, "distinct built-in TCBs");
_Static_assert(0 < BOOT_AUDIO_PRIORITY && BOOT_AUDIO_PRIORITY < BOOT_GUI_PRIORITY &&
               BOOT_GUI_PRIORITY < BOOT_USB_PRIORITY && BOOT_USB_PRIORITY < BOOT_IDLE_PRIORITY &&
               BOOT_IDLE_PRIORITY <= ROS_PRIORITY_COUNT, "first dispatch order");
_Static_assert(((BBK_GUI_SP | BBK_IDLE_SP | BBK_AUDIO_SP | BBK_USB_SP) & 3u) == 0,
               "word-aligned initial stack tops");
_Static_assert(BBK_GUI_SP + sizeof(NativeTaskInitialFrame) <= BBK_IDLE_SP &&
               BBK_IDLE_SP + sizeof(NativeTaskInitialFrame) <= BBK_AUDIO_SP &&
               BBK_AUDIO_SP + sizeof(NativeTaskInitialFrame) <= BBK_USB_SP &&
               BBK_USB_SP == BBK_UART_CURSOR, "disjoint cold-start frames");
_Static_assert(sizeof(&native_gui_task)==sizeof(native_addr32) &&
               sizeof(&native_audio_Worker)==sizeof(native_addr32) &&
               sizeof(&native_system_IdleTask)==sizeof(native_addr32) &&
               sizeof(&native_usb_task)==sizeof(native_addr32), "C33 task PC width");

/* Keep arguments and temporary spills out of the handoff to sys_sta.
 * The scheduler records its physical entry SP as the initial IRQ stack. */
static __attribute__((noinline)) void prepare_system_tasks(void)
{
    native_system_MaskInterrupts();
    native_usb_init();
    native_ros_sys_ini();
    /* No C call through a common function type. sta_tsk sets the PC
     * in the initial frame and clears all sixteen saved registers. */
    native_ros_vcre_tsk(BOOT_GUI_TASK,(native_addr32)native_gui_task,BOOT_GUI_PRIORITY,BBK_GUI_SP);
    native_ros_vcre_tsk(BOOT_AUDIO_TASK,(native_addr32)native_audio_Worker,BOOT_AUDIO_PRIORITY,BBK_AUDIO_SP);
    native_ros_vcre_tsk(BOOT_IDLE_TASK,(native_addr32)native_system_IdleTask,BOOT_IDLE_PRIORITY,BBK_IDLE_SP);
    native_ros_vcre_tsk(BOOT_USB_TASK,(native_addr32)native_usb_task,BOOT_USB_PRIORITY,BBK_USB_SP);
    native_ros_sta_tsk(BOOT_AUDIO_TASK,0);
    native_ros_sta_tsk(BOOT_GUI_TASK,0);
    native_ros_sta_tsk(BOOT_USB_TASK,0);
    native_ros_sta_tsk(BOOT_IDLE_TASK,0);
    /* The USB panel resumes this task after boot. */
    native_ros_sus_tsk(BOOT_USB_TASK);
}

BOOT_FN(native_system_StartTasks)
void native_system_StartTasks(void)
{
    prepare_system_tasks();
    native_system_UnmaskInterrupts();
    native_ros_sys_sta();
}

static __attribute__((noinline)) void disable_boot_sources(void)
{
    for(unsigned p=C33_REG_ADDR(C33_INTERRUPT.enable[0]);p<=C33_REG_ADDR(C33_INTERRUPT.enable[9]);++p)BOOT_B(p)=0;
}

__attribute__((used,noinline,noreturn,section(".c_body_native_system_ResetEntry")))
void native_system_ResetEntry_body(void)
{
    disable_boot_sources();
    native_system_CopyBootstrap(BBK_BOOT_RUN,BBK_BOOT_LOAD,BBK_BOOT_LENGTH);
    native_runtime_initialize_data();
    native_system_ResetConsoleInput();
    (void)native_runtime_initialize();
    native_system_StartTasks();
    native_runtime_StopForever();
}
