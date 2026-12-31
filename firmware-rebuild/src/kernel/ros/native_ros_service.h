/* SPDX-License-Identifier: Apache-2.0
 * S1C33 ROS service boundary. The C body owns all service policy.
 */
#ifndef NATIVE_ROS_SERVICE_H
#define NATIVE_ROS_SERVICE_H
#include "native_ros_sync.h"

/* Shared by set/get time, cyclic timers and alarms. Only epoch and tick
 * are copied by the services. The middle halfword belongs to the caller. */
typedef struct native_ros_time {
    native_u16 epoch, padding;
    native_u32 tick;
} native_ros_time;
_Static_assert(sizeof(native_ros_time)==8 && offsetof(native_ros_time,tick)==4,
               "ROS SYSTIME ABI");

/* The ROS API saves the current PSR immediately below the caller PC. C's
 * volatile local supplies that word. The compiler allocates one PSR word plus any outgoing argument word. SUB SP
 * preserves PSR on C33. CALL pushes the C return PC below the frame.
 * Keep the intermediate mask in R4 across both C operations. This avoids
 * clobbering any argument register or changing the service dispatch ABI.
 * RETI consumes both the saved PSR and caller PC. The normal C return is
 * unreachable on hardware but required by the compiler: marking this call
 * unreachable would delete the continuation of a same-unit C caller.
 * The linked audit checks the live sequence and the unused ADD SP/RET. */
#define ROS_CAPTURE_AND_MASK() \
        volatile unsigned saved_psr; \
        register unsigned status_value __asm__("r4"); \
        __asm__ volatile("ld.w %0, %%psr" : "=r"(status_value) :: "memory"); \
        saved_psr=status_value; \
        status_value&=255u; \
        __asm__ volatile("" : "+r"(status_value)); \
        status_value|=7u<<8; \
        __asm__ volatile("ld.w %%psr, %0" :: "r"(status_value) : "memory","cc");
#define ROS_SERVICE_AS(result,name,args,done,...) \
    extern int name##_body(__VA_ARGS__); \
    __attribute__((noinline,section(".c_" #name))) result name(__VA_ARGS__) { \
        ROS_CAPTURE_AND_MASK(); \
        register int service_result __asm__("r4")=name##_body args; \
        __asm__ volatile("reti" :: "r"(service_result) : "memory"); \
        done; \
    }
#define ROS_SERVICE(name,args,...) \
    ROS_SERVICE_AS(int,name,args,return service_result,__VA_ARGS__)
#define ROS_EXIT_SERVICE(name) \
    ROS_SERVICE_AS(void,name,(),return,void)
#define ROS_EXPORTED_SERVICE(name,args,...) \
    __attribute__((used,noinline)) int name(__VA_ARGS__); \
    ROS_SERVICE(name,args,__VA_ARGS__)
#endif
