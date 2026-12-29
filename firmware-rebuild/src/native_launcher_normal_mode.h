/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_LAUNCHER_NORMAL_MODE_H
#define NATIVE_LAUNCHER_NORMAL_MODE_H
/* Exact machine result is full word0. Known two callers ignore it; no vendor
 * public SDK nominal signature is asserted for this private original entry. */
unsigned native_launcher_UseNormalStatusMode(void);
#endif
