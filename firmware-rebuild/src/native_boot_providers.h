/* SPDX-License-Identifier: Apache-2.0
 * Direct declarations of the C providers for the boot dispatch tables.
 * The compiler checks these against each provider in its own translation unit.
 */
#ifndef NATIVE_BOOT_PROVIDERS_H
#define NATIVE_BOOT_PROVIDERS_H
#include "native_gui_text_font.h"

/* Frame buffer */
volatile u8 *native_gui_fb2_Open(SDKGC *gc);
void native_gui_fb2_SetPalette(SDKGC *gc,int first,int count,GCColor *colors);
void native_gui_fb2_GetPalette(SDKGC *gc,int first,int count,GCColor *colors);
void native_gui_fb2_DrawPixel(volatile GC *gc,int x,int y,u32 color);
u32 native_gui_fb2_ReadPixel(volatile GC *gc,int x,int y);
void native_gui_fb2_DrawHLine(volatile GC *gc,int x,int y,int width,unsigned color);
void native_gui_fb2_PutHLine(SDKGC *handle,int x,int y,int width,void *input);
void native_gui_fb2_GetHLine(SDKGC *handle,int x,int y,int width,void *output);
void native_gui_fb2_DrawVLine(volatile GC *gc,int x,int y,int height,unsigned color);
void native_gui_fb2_PutVLine(SDKGC *handle,int x,int y,int height,void *input);
void native_gui_fb2_GetVLine(SDKGC *handle,int x,int y,int height,void *output);
void native_gui_fb2_Blit(volatile GC *dst,int dx,int dy,int width,int height,volatile GC *src,int sx,int sy);
void native_gui_fb2_PutBox(volatile GC *gc,int x,int y,int width,int height,void *buffer,int stride);
void native_gui_fb2_GetBox(SDKGC *handle,int x,int y,int width,int height,void *output,int pitch);
void native_gui_fb2_PutBoxMask(volatile GC *gc,int x,int y,int width,int height,void *buffer,int stride,u32 key);
void native_gui_fb2_CopyBox(volatile GC *gc,int x,int y,int width,int height,int nx,int ny);
u32 native_gui_fb_MapColor(volatile GC *gc,const volatile u8 *rgb);
int native_gui_fb2_PutImageArea(SDKGC *handle,unsigned x,unsigned y,unsigned width,unsigned height,u8 *input,int picture_x,int picture_y,int picture_width);

/* Input */
int native_gui_ial_UpdateMouse(void);
int native_gui_ial_GetMouseX(void);
int native_gui_ial_GetMouseY(void);
void native_gui_ial_SetMouseXY(int x,int y);
int native_gui_ial_GetMouseButton(void);
void native_gui_ial_SetMouseRange(int left,int top,int right,int bottom);
void native_gui_ial_SuspendMouse(void);
void native_gui_ial_ResumeMouse(void);
int native_gui_ial_UpdateKeyboard(void);
const signed char *native_gui_lifecycle_GetKeyboardState(void);
void native_gui_ial_SuspendKeyboard(void);
void native_gui_ial_ResumeKeyboard(void);
void native_gui_ial_SetLeds(unsigned leds);
int native_gui_ial_WaitEvent(unsigned is_return);

/* GAL properties */
int native_gui_gal_BytesPerPixel(volatile GC *gc);
int native_gui_gal_BitsPerPixel(struct T_GAL_GraphicContext *gc);
int native_gui_gal_Width(struct T_GAL_GraphicContext *handle);
int native_gui_gal_Height(struct T_GAL_GraphicContext *handle);
int native_gui_gal_Colors(struct T_GAL_GraphicContext *handle);
int native_gui_gal_AllocateGC(SDKGC *handle,int width,int height,int depth,SDKGC **output);
void native_gui_gal_FreeGC(SDKGC *handle);

/* GAL drawing */
void native_gui_gal_EnableClipping(volatile GC *gc);
void native_gui_gal_DisableClipping(volatile GC *gc);
int native_gui_gal_SetClipping(volatile GC *gc,int left,int top,int right,int bottom);
int native_gui_gal_GetClipping(volatile GC *gc,volatile int *left,volatile int *top,volatile int *right,volatile int *bottom);
int native_gui_gal_GetBgColor(SDKGC *handle,unsigned *color);
int native_gui_gal_SetBgColor(SDKGC *handle,unsigned color);
int native_gui_gal_GetFgColor(volatile GC *gc,volatile u32 *out);
int native_gui_gal_SetFgColor(volatile GC *gc,u32 color);
u32 native_gui_gal_MapColor(volatile GC *gc,const volatile u8 *rgb);
int native_gui_gal_UnmapPixel(volatile GC *gc,u32 pixel,volatile u8 *rgb);
int native_gui_gal_PackColors(SDKGC *handle,void *buffer,GCColor *colors,int length);
int native_gui_gal_UnpackPixels(SDKGC *handle,void *buffer,GCColor *colors,int length);
int native_gui_gal_GetPalette(SDKGC *handle,int first,int count,GCColor *colors);
int native_gui_gal_SetPalette(SDKGC *handle,int first,int count,GCColor *colors);
int native_gui_gal_SetColorfulPalette(SDKGC *handle);
unsigned native_gui_gal_BoxSize(SDKGC *handle,int width,int height);
int native_gui_gal_FillRect(volatile GC *gc,int x,int y,int width,int height,u32 color);
int native_gui_gal_PutBox(volatile GC *gc,int x,int y,int width,int height,void *buffer);
int native_gui_gal_GetBox(SDKGC *handle,int x,int y,int width,int height,void *buffer);
int native_gui_gal_PutBoxMask(volatile GC *gc,int x,int y,int width,int height,void *buffer,u32 key);
int native_gui_gal_ScaleBox(volatile GC *gc,int sw,int sh,void *source,int dw,int dh,void *destination);
int native_gui_gal_CopyBox(volatile GC *gc,int x,int y,int width,int height,int nx,int ny);
int native_gui_gal_CrossBlit(volatile GC *src,int sx,int sy,int width,int height,volatile GC *dst,int dx,int dy);
int native_gui_gal_DrawHLine(volatile GC *gc,int x,int y,int width,u32 color);
int native_gui_gal_PutHLine(SDKGC *handle,int x,int y,int width,void *buffer);
int native_gui_gal_GetHLine(SDKGC *handle,int x,int y,int width,void *buffer);
int native_gui_gal_DrawVLine(volatile GC *gc,int x,int y,int height,u32 color);
int native_gui_gal_PutVLine(SDKGC *handle,int x,int y,int height,void *buffer);
int native_gui_gal_GetVLine(SDKGC *handle,int x,int y,int height,void *buffer);
int native_gui_gal_DrawPixel(volatile GC *gc,int x,int y,u32 color);
int native_gui_gal_GetPixel(volatile GC *gc,int x,int y,volatile u32 *out);
int native_gui_gal_DrawCircle(SDKGC *handle,int x,int y,int radius,u32 color);
int native_gui_gal_DrawLine(volatile GC *gc,int x1,int y1,int x2,int y2,u32 color);
int native_gui_gal_DrawRect(volatile GC *gc,int x1,int y1,int x2,int y2,u32 color);
int native_gui_gal_DrawEllipse(SDKGC *handle,int x,int y,int rx,int ry,u32 pixel);
int native_gui_gal_DrawEllipseArc(SDKGC *handle,int x,int y,int rx,int ry, int x1,int y1,int x2,int y2,u32 pixel);
int native_gui_gal_FillEllipseArc(SDKGC *handle,int x,int y,int rx,int ry, int x1,int y1,int x2,int y2,u32 pixel);
int native_gui_gal_DrawArc(SDKGC *handle,int x,int y,int first,int last,int radius,u32 color);
int native_gui_gal_PutImageArea(SDKGC *handle,int x,int y,int width,int height,u8 *image);
int native_gui_gal_PutSubImageArea(SDKGC *handle,int x,int y,int width,int height,u8 *image,int delta_x,int delta_y);

/* Context */
SDKGC *native_gui_gc_Open(SDKGC *handle);
void native_gui_gc_Close(SDKGC *handle);

/* Memory contexts */
SDKGC *native_gui_gc_AllocateMemGC(SDKGC *handle);
int native_gui_gc_MapMemGC(SDKGC *handle,int width,int height,int planes,int bpp,int pitch,int size,void *pixels);
void native_gui_gc_FreeMemGC(SDKGC *gc);
int native_gui_gc_ClipPoint(volatile GC *gc,int x,int y);
void native_gui_gc_FillRect(volatile GC *gc,int x,int y,int width,int height,unsigned color);

/* ISO */
int native_gui_text_ISOCharLength(const unsigned char *text,int bytes);
int native_gui_text_ISOCharOffset(const unsigned char *text);
int native_gui_text_ISOCharCount(const unsigned char *text,int bytes);
unsigned native_gui_font_ISOMatches(const unsigned char *s);
int native_gui_text_ISOSubstring(const unsigned char *text,int bytes);
const unsigned char *native_gui_text_ISONextWord(const unsigned char *text,int bytes,T_GUI_WordInfo *word);
int native_gui_text_ISOPosition(const unsigned char *text,int bytes);

/* GB2312 */
int native_gui_text_GB2312CharLength(const unsigned char *text,int bytes);
int native_gui_text_GB2312CharOffset(const unsigned char *text);
int native_gui_text_DBCSCharCount(const unsigned char *text,int bytes);
unsigned native_gui_font_GB2312Matches(const unsigned char *s);
int native_gui_text_GB2312Substring(const unsigned char *text,int bytes);
const unsigned char *native_gui_text_DBCSNextWord(const unsigned char *text,int bytes,T_GUI_WordInfo *word);
int native_gui_text_GB2312Position(const unsigned char *text,int bytes);

/* GBK */
int native_gui_text_GBKCharLength(const unsigned char *text,int bytes);
int native_gui_text_GBKCharOffset(const unsigned char *text);
unsigned native_gui_font_GBKMatches(const unsigned char *s);
int native_gui_text_GBKSubstring(const unsigned char *text,int bytes);
int native_gui_text_GBKPosition(const unsigned char *text,int bytes);

/* Bitmap fonts */
int native_gui_text_RawCharWidth(TextLogFont *logfont,TextDevFont *font,const unsigned char *text,int bytes);
int native_gui_text_RawStringWidth(TextLogFont *logfont,TextDevFont *font,const unsigned char *text,int bytes,int extra);
int native_gui_text_RawWidth(TextLogFont *logfont,TextDevFont *font);
int native_gui_text_RawHeight(TextLogFont *logfont,TextDevFont *font);
int native_gui_text_RawSize(TextLogFont *logfont,TextDevFont *font,int expected);
int native_gui_text_RawDescent(TextLogFont *logfont,TextDevFont *font);
unsigned native_gui_text_RawBitmapSize(TextLogFont *logfont,TextDevFont *font,const unsigned char *text,int bytes);
unsigned native_gui_text_RawMaxBitmapSize(TextLogFont *logfont,TextDevFont *font);
const void *native_gui_text_RawBitmap(TextLogFont *logfont,TextDevFont *font,const unsigned char *text,int bytes);

/* Variable-width fonts */
int native_gui_vbf_CharWidth(TextLogFont *log,TextDevFont *dev,const unsigned char *text,int length);
int native_gui_vbf_StringWidth(TextLogFont *log,TextDevFont *dev,const unsigned char *text,int length,int extra);
int native_gui_vbf_AverageWidth(TextLogFont *log,TextDevFont *dev);
int native_gui_vbf_MaxWidth(TextLogFont *log,TextDevFont *dev);
int native_gui_vbf_Height(TextLogFont *log,TextDevFont *dev);
int native_gui_vbf_Size(TextLogFont *log,TextDevFont *dev,int expected);
int native_gui_vbf_Ascent(TextLogFont *log,TextDevFont *dev);
int native_gui_vbf_Descent(TextLogFont *log,TextDevFont *dev);
unsigned native_gui_vbf_BitmapSize(TextLogFont *log,TextDevFont *dev,const unsigned char *text,int length);
unsigned native_gui_vbf_MaxBitmapSize(TextLogFont *log,TextDevFont *dev);
const void *native_gui_vbf_Bitmap(TextLogFont *log,TextDevFont *dev,const unsigned char *text,int length);
#endif
