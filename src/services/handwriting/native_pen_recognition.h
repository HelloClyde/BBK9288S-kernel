/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_PEN_RECOGNITION_H
#define NATIVE_PEN_RECOGNITION_H
#include "native_pen_model.h"
void native_pen_NormalizeStrokeFeatures(unsigned char*,unsigned,native_pen_context*);
void native_pen_ExtractDirectionFeatures(unsigned char*,unsigned,native_pen_context*);
void native_pen_EvaluateCandidates(unsigned short*,native_pen_context*);
int native_pen_Recognize(unsigned char*,unsigned,unsigned short*,native_pen_context*);
int native_pen_FindCaptureRegion(int,int);
void native_pen_DrawPoint(int,int);
void native_pen_DrawLine(int,int,int,int);
unsigned native_pen_CaptureAndRecognize(void);
#endif
