/* SPDX-License-Identifier: GPL-3.0-only */
#include "app_refresh.h"
#include "file_protocol.h"
int d88_app_refresh_available(void) {return 0;}
int d88_app_refresh_execute(d88_app_refresh_result *r) {(void)r;return D88_FILE_E_UNSUPPORTED;}
