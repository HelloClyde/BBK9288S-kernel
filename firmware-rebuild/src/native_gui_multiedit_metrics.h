/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_MULTIEDIT_METRICS_H
#define NATIVE_GUI_MULTIEDIT_METRICS_H
#include "native_gui_multiedit_lines.h"
int native_gui_multiedit_BreakPosition(int,volatile NativeMultiEditState*,int);
void native_gui_multiedit_MeasureNode(int,volatile NativeMultiEditState*,volatile NativeMultiEditLine*);
void native_gui_multiedit_MeasureNodeCurrent(int,volatile NativeMultiEditLine*);
void native_gui_multiedit_BuildWraps(int,volatile NativeMultiEditState*,volatile NativeMultiEditLine*);
unsigned native_gui_multiedit_ColumnCapacity(int);
int native_gui_multiedit_MaximumLineWidth(int,volatile NativeMultiEditState*);
#endif
