/* SPDX-License-Identifier: Apache-2.0
 * UART transmit vector 58. ent_int saves interrupted GPRs and ALR/AHR
 * before any normal C work. ret_int is terminal, its trailing RET is
 * unreachable just as in the original vector entries. */
#include "native_ros_flag_calls.h"
#include "native_interrupt_entry.h"
#include "native_board_registers.h"
#include "native_service_ram.h"
#include "native_gui_boot.h"
#include "physical_read_cpu.h"

#define UART_ACK C33_REG_ADDR(C33_INTERRUPT.flags[6])
#define UART_DATA_TX C33_UART.tx
#define UART_TX_COUNT native_uart_Transmit.count
#define UART_TX_OUT native_uart_TransmitIndices.out

C33_IRQ_BODY(native_uart_TransmitIRQ)
void native_uart_TransmitIRQ_body(void)
{
    physical_atomic_set(UART_ACK,2);
    unsigned count=UART_TX_COUNT;
    if(count){
        unsigned char pos=UART_TX_OUT;
        UART_TX_OUT=pos+1u;
        UART_DATA_TX=BOOT_B((unsigned)native_uart_Transmit.bytes+pos);
        UART_TX_COUNT=count-1u;
    }else (void)native_ros_set_flg(1,4);
}
C33_ROS_IRQ(native_uart_TransmitIRQ)

