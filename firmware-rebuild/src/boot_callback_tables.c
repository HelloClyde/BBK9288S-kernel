/* SPDX-License-Identifier: Apache-2.0
 * These read-only fragments initialize the live driver records in RAM.
 * The frame buffer, context and GAL records have non-callable gaps.
 * The first 11 font methods are populated, followed by six null methods
 * in the adjacent record. Aliased callbacks use the same C symbol.
 */
#include "native_boot_providers.h"
#include "native_ial_record.h"
#define TABLE(tag,kind,bytes) TABLE_TYPE(tag,struct kind,bytes)
#define TABLE_TYPE(tag,kind,bytes) \
    _Static_assert(sizeof(kind)==(bytes),#kind); \
    __attribute__((used,section(".boot_calls." #tag),aligned(4))) \
    const kind native_boot_calls_##tag
#define MEMBER(T,m) __typeof__(((T *)0)->m) m

struct BootFramebuffer {
    __typeof__(&native_gui_fb2_Open) Open;
    __typeof__(&native_gui_fb2_SetPalette) SetPalette;
    __typeof__(&native_gui_fb2_GetPalette) GetPalette;
    __typeof__(&native_gui_fb2_DrawPixel) DrawPixel;
    __typeof__(&native_gui_fb2_ReadPixel) ReadPixel;
    __typeof__(&native_gui_fb2_DrawHLine) DrawHLine;
    __typeof__(&native_gui_fb2_PutHLine) PutHLine;
    __typeof__(&native_gui_fb2_GetHLine) GetHLine;
    __typeof__(&native_gui_fb2_DrawVLine) DrawVLine;
    __typeof__(&native_gui_fb2_PutVLine) PutVLine;
    __typeof__(&native_gui_fb2_GetVLine) GetVLine;
    __typeof__(&native_gui_fb2_Blit) Blit;
    __typeof__(&native_gui_fb2_PutBox) PutBox;
    __typeof__(&native_gui_fb2_GetBox) GetBox;
    __typeof__(&native_gui_fb2_PutBoxMask) PutBoxMask;
    __typeof__(&native_gui_fb2_CopyBox) CopyBox;
    __typeof__(&native_gui_fb_MapColor) MapColor;
    __typeof__(&native_gui_fb2_PutImageArea) PutImageArea;
};
TABLE(framebuffer,BootFramebuffer,72)={
    .Open=native_gui_fb2_Open,
    .SetPalette=native_gui_fb2_SetPalette,
    .GetPalette=native_gui_fb2_GetPalette,
    .DrawPixel=native_gui_fb2_DrawPixel,
    .ReadPixel=native_gui_fb2_ReadPixel,
    .DrawHLine=native_gui_fb2_DrawHLine,
    .PutHLine=native_gui_fb2_PutHLine,
    .GetHLine=native_gui_fb2_GetHLine,
    .DrawVLine=native_gui_fb2_DrawVLine,
    .PutVLine=native_gui_fb2_PutVLine,
    .GetVLine=native_gui_fb2_GetVLine,
    .Blit=native_gui_fb2_Blit,
    .PutBox=native_gui_fb2_PutBox,
    .GetBox=native_gui_fb2_GetBox,
    .PutBoxMask=native_gui_fb2_PutBoxMask,
    .CopyBox=native_gui_fb2_CopyBox,
    .MapColor=native_gui_fb_MapColor,
    .PutImageArea=native_gui_fb2_PutImageArea,
};

/* Initialize the record installed in native_gui_input_driver_pointer. No untyped slot casts. */
TABLE_TYPE(input,LifecycleInput,56)={
    .UpdateMouse=native_gui_ial_UpdateMouse,
    .GetMouseX=native_gui_ial_GetMouseX,
    .GetMouseY=native_gui_ial_GetMouseY,
    .SetMouseXY=native_gui_ial_SetMouseXY,
    .GetMouseButton=native_gui_ial_GetMouseButton,
    .SetMouseRange=native_gui_ial_SetMouseRange,
    .SuspendMouse=native_gui_ial_SuspendMouse,
    .ResumeMouse=native_gui_ial_ResumeMouse,
    .UpdateKeyboard=native_gui_ial_UpdateKeyboard,
    .GetKeyboardState=native_gui_lifecycle_GetKeyboardState,
    .SuspendKeyboard=native_gui_ial_SuspendKeyboard,
    .ResumeKeyboard=native_gui_ial_ResumeKeyboard,
    .SetLeds=native_gui_ial_SetLeds,
    .WaitEvent=native_gui_ial_WaitEvent,
};

struct BootGalProperties {
    __typeof__(&native_gui_gal_BytesPerPixel) BytesPerPixel;
    __typeof__(&native_gui_gal_BitsPerPixel) BitsPerPixel;
    __typeof__(&native_gui_gal_Width) Width;
    __typeof__(&native_gui_gal_Height) Height;
    __typeof__(&native_gui_gal_Colors) Colors;
    __typeof__(&native_gui_gal_AllocateGC) AllocateGC;
    __typeof__(&native_gui_gal_FreeGC) FreeGC;
};
TABLE(gal_properties,BootGalProperties,28)={
    .BytesPerPixel=native_gui_gal_BytesPerPixel,
    .BitsPerPixel=native_gui_gal_BitsPerPixel,
    .Width=native_gui_gal_Width,
    .Height=native_gui_gal_Height,
    .Colors=native_gui_gal_Colors,
    .AllocateGC=native_gui_gal_AllocateGC,
    .FreeGC=native_gui_gal_FreeGC,
};

struct BootGalDraw {
    __typeof__(&native_gui_gal_EnableClipping) EnableClipping;
    __typeof__(&native_gui_gal_DisableClipping) DisableClipping;
    __typeof__(&native_gui_gal_SetClipping) SetClipping;
    __typeof__(&native_gui_gal_GetClipping) GetClipping;
    __typeof__(&native_gui_gal_GetBgColor) GetBgColor;
    __typeof__(&native_gui_gal_SetBgColor) SetBgColor;
    __typeof__(&native_gui_gal_GetFgColor) GetFgColor;
    __typeof__(&native_gui_gal_SetFgColor) SetFgColor;
    __typeof__(&native_gui_gal_MapColor) MapColor;
    __typeof__(&native_gui_gal_UnmapPixel) UnmapPixel;
    __typeof__(&native_gui_gal_PackColors) PackColors;
    __typeof__(&native_gui_gal_UnpackPixels) UnpackPixels;
    __typeof__(&native_gui_gal_GetPalette) GetPalette;
    __typeof__(&native_gui_gal_SetPalette) SetPalette;
    __typeof__(&native_gui_gal_SetColorfulPalette) SetColorfulPalette;
    __typeof__(&native_gui_gal_BoxSize) BoxSize;
    __typeof__(&native_gui_gal_FillRect) FillRect;
    __typeof__(&native_gui_gal_PutBox) PutBox;
    __typeof__(&native_gui_gal_GetBox) GetBox;
    __typeof__(&native_gui_gal_PutBoxMask) PutBoxMask;
    __typeof__(&native_gui_gal_ScaleBox) ScaleBox;
    __typeof__(&native_gui_gal_CopyBox) CopyBox;
    __typeof__(&native_gui_gal_CrossBlit) CrossBlit;
    __typeof__(&native_gui_gal_DrawHLine) DrawHLine;
    __typeof__(&native_gui_gal_PutHLine) PutHLine;
    __typeof__(&native_gui_gal_GetHLine) GetHLine;
    __typeof__(&native_gui_gal_DrawVLine) DrawVLine;
    __typeof__(&native_gui_gal_PutVLine) PutVLine;
    __typeof__(&native_gui_gal_GetVLine) GetVLine;
    __typeof__(&native_gui_gal_DrawPixel) DrawPixel;
    __typeof__(&native_gui_gal_GetPixel) GetPixel;
    __typeof__(&native_gui_gal_DrawCircle) DrawCircle;
    __typeof__(&native_gui_gal_DrawLine) DrawLine;
    __typeof__(&native_gui_gal_DrawRect) DrawRect;
    __typeof__(&native_gui_gal_DrawEllipse) DrawEllipse;
    __typeof__(&native_gui_gal_DrawEllipseArc) DrawEllipseArc;
    __typeof__(&native_gui_gal_FillEllipseArc) FillEllipseArc;
    __typeof__(&native_gui_gal_DrawArc) DrawArc;
    __typeof__(&native_gui_gal_PutImageArea) PutImageArea;
    __typeof__(&native_gui_gal_PutSubImageArea) PutSubImageArea;
};
TABLE(gal_draw,BootGalDraw,160)={
    .EnableClipping=native_gui_gal_EnableClipping,
    .DisableClipping=native_gui_gal_DisableClipping,
    .SetClipping=native_gui_gal_SetClipping,
    .GetClipping=native_gui_gal_GetClipping,
    .GetBgColor=native_gui_gal_GetBgColor,
    .SetBgColor=native_gui_gal_SetBgColor,
    .GetFgColor=native_gui_gal_GetFgColor,
    .SetFgColor=native_gui_gal_SetFgColor,
    .MapColor=native_gui_gal_MapColor,
    .UnmapPixel=native_gui_gal_UnmapPixel,
    .PackColors=native_gui_gal_PackColors,
    .UnpackPixels=native_gui_gal_UnpackPixels,
    .GetPalette=native_gui_gal_GetPalette,
    .SetPalette=native_gui_gal_SetPalette,
    .SetColorfulPalette=native_gui_gal_SetColorfulPalette,
    .BoxSize=native_gui_gal_BoxSize,
    .FillRect=native_gui_gal_FillRect,
    .PutBox=native_gui_gal_PutBox,
    .GetBox=native_gui_gal_GetBox,
    .PutBoxMask=native_gui_gal_PutBoxMask,
    .ScaleBox=native_gui_gal_ScaleBox,
    .CopyBox=native_gui_gal_CopyBox,
    .CrossBlit=native_gui_gal_CrossBlit,
    .DrawHLine=native_gui_gal_DrawHLine,
    .PutHLine=native_gui_gal_PutHLine,
    .GetHLine=native_gui_gal_GetHLine,
    .DrawVLine=native_gui_gal_DrawVLine,
    .PutVLine=native_gui_gal_PutVLine,
    .GetVLine=native_gui_gal_GetVLine,
    .DrawPixel=native_gui_gal_DrawPixel,
    .GetPixel=native_gui_gal_GetPixel,
    .DrawCircle=native_gui_gal_DrawCircle,
    .DrawLine=native_gui_gal_DrawLine,
    .DrawRect=native_gui_gal_DrawRect,
    .DrawEllipse=native_gui_gal_DrawEllipse,
    .DrawEllipseArc=native_gui_gal_DrawEllipseArc,
    .FillEllipseArc=native_gui_gal_FillEllipseArc,
    .DrawArc=native_gui_gal_DrawArc,
    .PutImageArea=native_gui_gal_PutImageArea,
    .PutSubImageArea=native_gui_gal_PutSubImageArea,
};

struct BootGcLifetime {
    __typeof__(&native_gui_gc_Open) Open;
    __typeof__(&native_gui_gc_Close) Close;
};
TABLE(gc_lifetime,BootGcLifetime,8)={
    .Open=native_gui_gc_Open,
    .Close=native_gui_gc_Close,
};

struct BootGcMem {
    __typeof__(&native_gui_gc_AllocateMemGC) AllocateMemGC;
    __typeof__(&native_gui_gc_MapMemGC) MapMemGC;
    __typeof__(&native_gui_gc_FreeMemGC) FreeMemGC;
    __typeof__(&native_gui_gc_ClipPoint) ClipPoint;
    __typeof__(&native_gui_gc_FillRect) FillRect;
};
TABLE(gc_mem,BootGcMem,20)={
    .AllocateMemGC=native_gui_gc_AllocateMemGC,
    .MapMemGC=native_gui_gc_MapMemGC,
    .FreeMemGC=native_gui_gc_FreeMemGC,
    .ClipPoint=native_gui_gc_ClipPoint,
    .FillRect=native_gui_gc_FillRect,
};

struct BootCharset {
    MEMBER(TextCharsetOps,len_first_char);
    MEMBER(TextCharsetOps,char_offset);
    MEMBER(TextCharsetOps,nr_chars_in_str);
    MEMBER(TextCharsetOps,is_this_charset);
    MEMBER(TextCharsetOps,len_first_substr);
    MEMBER(TextCharsetOps,get_next_word);
    MEMBER(TextCharsetOps,pos_first_char);
};
TABLE(iso,BootCharset,28)={
    .len_first_char=native_gui_text_ISOCharLength,
    .char_offset=native_gui_text_ISOCharOffset,
    .nr_chars_in_str=native_gui_text_ISOCharCount,
    .is_this_charset=native_gui_font_ISOMatches,
    .len_first_substr=native_gui_text_ISOSubstring,
    .get_next_word=native_gui_text_ISONextWord,
    .pos_first_char=native_gui_text_ISOPosition,
};
TABLE(gb2312,BootCharset,28)={
    .len_first_char=native_gui_text_GB2312CharLength,
    .char_offset=native_gui_text_GB2312CharOffset,
    .nr_chars_in_str=native_gui_text_DBCSCharCount,
    .is_this_charset=native_gui_font_GB2312Matches,
    .len_first_substr=native_gui_text_GB2312Substring,
    .get_next_word=native_gui_text_DBCSNextWord,
    .pos_first_char=native_gui_text_GB2312Position,
};
TABLE(gbk,BootCharset,28)={
    .len_first_char=native_gui_text_GBKCharLength,
    .char_offset=native_gui_text_GBKCharOffset,
    .nr_chars_in_str=native_gui_text_DBCSCharCount,
    .is_this_charset=native_gui_font_GBKMatches,
    .len_first_substr=native_gui_text_GBKSubstring,
    .get_next_word=native_gui_text_DBCSNextWord,
    .pos_first_char=native_gui_text_GBKPosition,
};

struct BootFont {
    MEMBER(TextFontOps,get_char_width);
    MEMBER(TextFontOps,get_str_width);
    MEMBER(TextFontOps,get_ave_width);
    MEMBER(TextFontOps,get_max_width);
    MEMBER(TextFontOps,get_font_height);
    MEMBER(TextFontOps,get_font_size);
    MEMBER(TextFontOps,get_font_ascent);
    MEMBER(TextFontOps,get_font_descent);
    MEMBER(TextFontOps,char_bitmap_size);
    MEMBER(TextFontOps,max_bitmap_size);
    MEMBER(TextFontOps,get_char_bitmap);
};
TABLE(raw,BootFont,44)={
    .get_char_width=native_gui_text_RawCharWidth,
    .get_str_width=native_gui_text_RawStringWidth,
    .get_ave_width=native_gui_text_RawWidth,
    .get_max_width=native_gui_text_RawWidth,
    .get_font_height=native_gui_text_RawHeight,
    .get_font_size=native_gui_text_RawSize,
    .get_font_ascent=native_gui_text_RawHeight,
    .get_font_descent=native_gui_text_RawDescent,
    .char_bitmap_size=native_gui_text_RawBitmapSize,
    .max_bitmap_size=native_gui_text_RawMaxBitmapSize,
    .get_char_bitmap=native_gui_text_RawBitmap,
};
TABLE(vbf,BootFont,44)={
    .get_char_width=native_gui_vbf_CharWidth,
    .get_str_width=native_gui_vbf_StringWidth,
    .get_ave_width=native_gui_vbf_AverageWidth,
    .get_max_width=native_gui_vbf_MaxWidth,
    .get_font_height=native_gui_vbf_Height,
    .get_font_size=native_gui_vbf_Size,
    .get_font_ascent=native_gui_vbf_Ascent,
    .get_font_descent=native_gui_vbf_Descent,
    .char_bitmap_size=native_gui_vbf_BitmapSize,
    .max_bitmap_size=native_gui_vbf_MaxBitmapSize,
    .get_char_bitmap=native_gui_vbf_Bitmap,
};
