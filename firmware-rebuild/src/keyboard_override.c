/* SPDX-License-Identifier: Apache-2.0
 * The pinned factory entry 02007E04 is itself a constant-zero readback.
 * This is its complete behavior, not a stand-in for an unknown driver. */
__attribute__((section(".c_native_gui_internal_KeyboardOverride")))
unsigned native_gui_internal_KeyboardOverride(void){return 0;}
