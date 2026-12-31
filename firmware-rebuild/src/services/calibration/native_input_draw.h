/* SPDX-License-Identifier: Apache-2.0 - private stock calibration callers. */
#ifndef NATIVE_INPUT_DRAW_H
#define NATIVE_INPUT_DRAW_H
int native_input_BlitCalibrationBox(volatile unsigned char *destination,int x,int y,int width,int height,const unsigned char *source);
void native_input_DrawCalibrationText(unsigned x,unsigned y,const unsigned char *text);
#endif
