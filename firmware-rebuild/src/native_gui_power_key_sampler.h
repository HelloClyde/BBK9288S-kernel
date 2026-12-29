/* SPDX-License-Identifier: Apache-2.0 - original mutable six-key producer. */
#ifndef NATIVE_GUI_POWER_KEY_SAMPLER_H
#define NATIVE_GUI_POWER_KEY_SAMPLER_H
/* The original caller's native_gui_power_keys6 is a tagged six-byte object.
 * Forward-declare that exact tag so its existing complete definition can be
 * included in either order; byte accesses below are its object representation. */
struct native_gui_power_keys6;
int native_gui_power_ReadHardwareKeys(struct native_gui_power_keys6 *out);
#include "native_runtime_bytes.h"
#endif
