/* SPDX-License-Identifier: Apache-2.0 */
#ifndef BBK_FM_NATIVE_H
#define BBK_FM_NATIVE_H
#include "fm_core.h"
int fm_native_context(void);
int fm_native_ready(void);
int fm_native_drive(unsigned drive);
int fm_native_free(unsigned drive,unsigned words[4]);
extern const fm_fs fm_native_fs;
unsigned resource_manager(unsigned,unsigned,unsigned,unsigned);
unsigned resource_manager_busy(void);
#endif
