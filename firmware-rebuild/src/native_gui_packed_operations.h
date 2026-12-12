/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_PACKED_OPERATIONS_H
#define NATIVE_GUI_PACKED_OPERATIONS_H
#include "raster_pixel.h"
unsigned native_gui_packed2_ApplyByteOperation(unsigned,unsigned,unsigned);
void native_gui_packed2_OperationRow(volatile u8*,int,int,int,const volatile u8*,unsigned,unsigned);
void native_gui_packed2_InvertPackedBox(volatile u8*,int,int,int,int);
void native_gui_ReverseScr(int,int,int,int,int);
void native_gui_DrawHVDotLine(int,int,int,int,unsigned);
#endif
