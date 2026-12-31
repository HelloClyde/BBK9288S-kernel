/* SPDX-License-Identifier: Apache-2.0
 * UART vectors 57 and 58. ent_int saves interrupted GPRs and ALR/AHR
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
#define UART_DATA_RX C33_UART.rx
#define UART_ERROR native_uart_Config.error
#define UART_THRESHOLD native_uart_Config.threshold
#define UART_TX_COUNT native_uart_Transmit.count
#define UART_TX_OUT native_uart_TransmitIndices.out
#define UART_RX_COUNT native_uart_Receive.count
#define UART_RX_IN native_uart_ReceiveIndices.in

C33_IRQ_BODY(native_uart_ReceiveIRQ)
void native_uart_ReceiveIRQ_body(void)
{
    physical_atomic_set(UART_ACK,1);
    unsigned count=UART_RX_COUNT;
    if(count==256u){
        UART_ERROR=(unsigned)-2;
    }else{
        unsigned char pos=UART_RX_IN;
        UART_RX_IN=pos+1u;
        BOOT_B((unsigned)native_uart_Receive.bytes+pos)=UART_DATA_RX;
        UART_RX_COUNT=++count;
        if((int)count<(int)UART_THRESHOLD)return;
        UART_THRESHOLD=256u-count;
    }
    (void)native_ros_set_flg(1,2);
}
C33_ROS_IRQ(native_uart_ReceiveIRQ)
