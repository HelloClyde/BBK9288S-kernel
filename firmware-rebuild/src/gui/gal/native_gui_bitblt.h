/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_BITBLT_H
#define NATIVE_GUI_BITBLT_H
struct raster_gc;
unsigned native_gui_MoveWindow(int,int,int,int,int,unsigned);
void native_gui_BitBlt(int,int,int,int,int,int,int,int,unsigned);
int native_gui_gal_CopyBox(volatile struct raster_gc*,int,int,int,int,int,int);
int native_gui_gal_CrossBlit(volatile struct raster_gc*,int,int,int,int,volatile struct raster_gc*,int,int);
void native_gui_fb2_CopyBox(volatile struct raster_gc*,int,int,int,int,int,int);
void native_gui_fb2_Blit(volatile struct raster_gc*,int,int,int,int,volatile struct raster_gc*,int,int);
void native_gui_packed2_GetBox(const volatile unsigned char*,int,int,int,int,volatile unsigned char*,int);
void native_gui_packed2_PutBox(volatile unsigned char*,int,int,int,int,const volatile unsigned char*,int);
void native_gui_packed2_GetRow(const volatile unsigned char*,int,int,int,volatile unsigned char*);
void native_gui_packed2_UnpackRow(const volatile unsigned char*,unsigned,volatile unsigned char*,unsigned);
#endif
