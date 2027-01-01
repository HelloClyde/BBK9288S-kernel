/* SPDX-License-Identifier: Apache-2.0
 * UART error vector 56 is a direct hardware interrupt without ROS entry. */
#include "native_interrupt_entry.h"
#include "native_board_registers.h"
#include "native_service_ram.h"
#include "native_gui_boot.h"
#include "physical_read_cpu.h"

C33_IRQ_BODY(native_uart_ErrorIRQ)
void native_uart_ErrorIRQ_body(void)
{
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[6]),0);
    native_uart_Config.error=(unsigned)-7;
}

/* The pinned 20-byte leaf borrows exactly R10 and R11. A strict byte
 * and register audit is required before installing this vector. An
 * ordinary CALL also needs four transient bytes beyond the saved pair. */
C33_LEAF_IRQ(native_uart_ErrorIRQ)
