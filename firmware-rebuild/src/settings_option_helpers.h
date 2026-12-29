/* SPDX-License-Identifier: Apache-2.0 */
#ifndef SETTINGS_OPTION_HELPERS_H
#define SETTINGS_OPTION_HELPERS_H
#include "system_settings_abi.h"
unsigned native_settings_IndexPoint(unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned);
int native_settings_PointIndex(unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned);
void native_settings_DrawOptionBitmap(unsigned,unsigned,unsigned,unsigned,unsigned,unsigned);
unsigned native_settings_OptionInit(unsigned,unsigned);
#include "native_gui_image_area.h"
#endif
