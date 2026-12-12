/* SPDX-License-Identifier: Apache-2.0 */
#ifndef SETTINGS_OPTION_HELPERS_H
#define SETTINGS_OPTION_HELPERS_H
#include "system_settings_abi.h"
unsigned native_settings_IndexPoint(unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned);
int native_settings_PointIndex(unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned);
void native_settings_DrawOptionBitmap(unsigned,unsigned,unsigned,unsigned,unsigned,unsigned);
unsigned native_settings_OptionInit(unsigned,unsigned);
#include "native_gui_image_area.h"
static inline void settings_backend_DrawBitmap(unsigned a0,int a1,int a2,int a3,int a4,unsigned a5)
{native_gui_PutImageArea((int)a0,(int)a1,(int)a2,(int)a3,(int)a4,(unsigned char*)a5);}
static inline void settings_backend_DrawBitmapPart(unsigned dc,int x,int y,int w,int h,unsigned image,int dx,int dy)
{native_gui_PutSubImageArea((int)dc,x,y,w,h,(unsigned char*)image,dx,dy);}
#endif
