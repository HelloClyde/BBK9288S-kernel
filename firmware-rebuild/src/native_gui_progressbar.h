/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_PROGRESSBAR_H
#define NATIVE_GUI_PROGRESSBAR_H
#include "basic_controls_abi.h"
typedef struct {unsigned minimum,maximum,position,step;} NativeProgressData;
_Static_assert(sizeof(NativeProgressData)==16,"progress data ABI");
_Static_assert(__builtin_offsetof(NativeProgressData,position)==8 &&
               __builtin_offsetof(NativeProgressData,step)==12,"progress data fields");
/* Private compiler pair ABI: low R4=remainder, high R5=quotient. */
unsigned long long native_runtime_QuotRemPair(int,int);
int native_gui_progressbar_proc(int,int,unsigned,unsigned);
void native_gui_progressbar_Paint(unsigned,int,volatile NativeProgressData*,unsigned);
void native_gui_progressbar_ClampNotify(unsigned,volatile NativeProgressData*,unsigned);
#endif
