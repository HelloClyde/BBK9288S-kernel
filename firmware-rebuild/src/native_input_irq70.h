/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_INPUT_IRQ70_H
#define NATIVE_INPUT_IRQ70_H
/* Hardware vector70. No ordinary CALL return: entry ends with CPU RETI. */
void native_input_irq70(void);
/* Private ordinary C body, not a second recovered original entry. */
void native_input_irq70_body(void);
#endif
