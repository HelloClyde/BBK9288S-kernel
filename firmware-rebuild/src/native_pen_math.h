/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_PEN_MATH_H
#define NATIVE_PEN_MATH_H
short native_pen_AngleFromRatio(short,short,const unsigned short*);
void native_pen_ProjectVector(const unsigned short*,short,short*,short,const unsigned short*,short);
int native_pen_AccumulateSort(unsigned short*,unsigned short*,short,const unsigned short*,const unsigned short*);
#endif
