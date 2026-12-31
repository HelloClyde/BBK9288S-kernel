/* SPDX-License-Identifier: Apache-2.0 - exact fixed-target SDK entry contracts. */
#ifndef NATIVE_GUI_FRAMES_H
#define NATIVE_GUI_FRAMES_H
struct T_GAL_GraphicContext;
int native_gui_gal_BitsPerPixel(struct T_GAL_GraphicContext*);
void native_gui_MoveTo(int,int,int);
void native_gui_LineTo(int,int,int);
void native_gui_DrawHVDotLine(int,int,int,int,unsigned);
void native_gui_Rectangle(int,int,int,int,int);
void native_gui_Draw3DUpFrame(int,int,int,int,int,int);
void native_gui_Draw3DDownFrame(int,int,int,int,int,int);
void native_gui_Draw3DUpThinFrame(int,int,int,int,int,int);
void native_gui_Draw3DDownThinFrame(int,int,int,int,int,int);
void native_gui_Draw3DBorder(int,int,int,int,int);
void native_gui_Draw3DControlFrame(int,int,int,int,int,int,unsigned);
void native_gui_DrawFlatControlFrameEx(int,int,int,int,int,int,int,int);
#endif
