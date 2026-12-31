/* Expanded SDK bitmap and native GAL bitmap service ABI. */
#ifndef NATIVE_GUI_BITMAP_H
#define NATIVE_GUI_BITMAP_H
typedef struct raster_gc GC;
#ifndef GUI_BITMAP_USE_SDK_TYPE
typedef struct T_GUI_Bitmap {int wType,wWidth,wHeight,wWidthBytes;unsigned char ubPlanes,ubBitsPixel;void *vpBits;unsigned uwTransparent;} T_GUI_Bitmap;
#endif
_Static_assert(sizeof(T_GUI_Bitmap)==28&&__builtin_offsetof(T_GUI_Bitmap,vpBits)==20&&__builtin_offsetof(T_GUI_Bitmap,uwTransparent)==24,"expanded bitmap ABI");
void native_gui_FillBoxWithBitmap(int,int,int,int,int,T_GUI_Bitmap*);
void native_gui_FillBoxWithBitmapPart(int,int,int,int,int,int,int,T_GUI_Bitmap*,int,int);
void native_gui_bitmap_CopyPart(unsigned,int,int,void*,int,int,const void*,int,int);
int native_gui_gal_BytesPerPixel(volatile GC*);
int native_gui_gal_PutBox(volatile GC*,int,int,int,int,void*);
int native_gui_gal_PutBoxMask(volatile GC*,int,int,int,int,void*,unsigned);
int native_gui_gal_ScaleBox(volatile GC*,int,int,void*,int,int,void*);
int native_gui_bitmap_Scale(volatile GC*,int,int,void*,int,int,void*);
void native_gui_fb2_PutBox(volatile GC*,int,int,int,int,void*,int);
void native_gui_fb2_PutBoxMask(volatile GC*,int,int,int,int,void*,int,unsigned);
#endif
