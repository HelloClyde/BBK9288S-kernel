#ifndef GUI_GAL_DRIVER_COMPLETION_H
#define GUI_GAL_DRIVER_COMPLETION_H
#include "raster_pixel.h"
void native_gui_hw_CopyBytes(const volatile u8*,volatile u8*,unsigned,unsigned);
void native_gui_packed2_BlitRow(volatile u8*,int,int,int,const volatile u8*,unsigned);
void native_gui_packed2_GetBox(const volatile u8*,int,int,int,int,volatile u8*,int);
void native_gui_packed2_ReadPackedRow(const volatile u8*,int,int,int,volatile u8*);
void native_gui_packed2_PutImageArea(volatile u8*,int,int,int,int,const volatile u8*,int,int,int);
unsigned native_gui_packed2_ReadBits(const volatile u8*,volatile u8*,volatile unsigned short*,unsigned);
void native_gui_packed2_WritePackedRow(volatile u8*,int,int,int,const volatile u8*,unsigned);
extern const volatile u8 native_gui_packed_tail_masks[];
void native_gui_fb2_PutHLine(SDKGC*,int,int,int,void*);
void native_gui_fb2_GetHLine(SDKGC*,int,int,int,void*);
void native_gui_fb2_PutVLine(SDKGC*,int,int,int,void*);
void native_gui_fb2_GetVLine(SDKGC*,int,int,int,void*);
void native_gui_fb2_GetBox(SDKGC*,int,int,int,int,void*,int);
int native_gui_fb2_PutImageArea(SDKGC*,unsigned,unsigned,unsigned,unsigned,u8*,int,int,int);
int native_gui_gal_GetPalette(SDKGC*,int,int,GCColor*);
int native_gui_gal_SetPalette(SDKGC*,int,int,GCColor*);
int native_gui_gal_GetBox(SDKGC*,int,int,int,int,void*);
int native_gui_gal_PutHLine(SDKGC*,int,int,int,void*);
int native_gui_gal_GetHLine(SDKGC*,int,int,int,void*);
int native_gui_gal_PutVLine(SDKGC*,int,int,int,void*);
int native_gui_gal_GetVLine(SDKGC*,int,int,int,void*);
int native_gui_gal_PutImageArea(SDKGC*,int,int,int,int,u8*);
int native_gui_gal_PutSubImageArea(SDKGC*,int,int,int,int,u8*,int,int);
#endif
