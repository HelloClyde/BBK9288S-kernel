/* SPDX-License-Identifier: Apache-2.0 - original boot-installed display ABI. */
#ifndef NATIVE_INPUT_IRAM_H
#define NATIVE_INPUT_IRAM_H
/* Raw legacy entry preserves every R0..R14 plus PSR and caller SP.
 * The ordinary C body never borrows ALR/AHR and has no callees.
 * Actual original74 does not consume the old caller's four integer arguments.
 */
void native_input_RotatePortraitScreen(void);
void native_input_RotatePortraitScreen_body(void);
#endif
