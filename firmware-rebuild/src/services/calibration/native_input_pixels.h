/* SPDX-License-Identifier: Apache-2.0 - private stock calibration drawing. */
#ifndef NATIVE_INPUT_PIXELS_H
#define NATIVE_INPUT_PIXELS_H
void native_input_ClearCalibrationScreen(void);
int native_input_DrawMonoGlyph(volatile unsigned char *destination,int x,int y,const unsigned char *source,int width,int height,int source_bytes,unsigned inversion);
void native_input_FillCalibrationRect(int x,int y,int width,int height,unsigned color);
void native_input_FillBufferRect(volatile unsigned char *destination,int x,int y,int width,int height,unsigned color);
void native_input_DrawAsciiGlyph(int x,int y,unsigned character);
#endif
