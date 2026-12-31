/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_dc_fields.h"
#include "native_hdc_font_state.h"
#include "native_power_display_ram.h"
#include "native_screen_layout.h"
#include "native_gui_mapping.h"
#include "native_runtime.h"
#include "native_ial_record.h"
#include "native_gui_font_lifecycle.h"
#include "native_gui_stock_images.h"
#define WORD(a) (*(volatile unsigned *)(a))
#define HDC_BASE(h) ((h) ? (unsigned)(h) : BBK_DC_SCREEN_ADDR)
void native_gui_hw_CopyBytes(const volatile unsigned char *,volatile unsigned char *,unsigned,unsigned);
_Static_assert(sizeof(TextLogFont)==72,"original logical font ABI");

static inline unsigned screen_bytes(void)
{
    int total=(int)(WORD(BBK_SCREEN_WIDTH_ADDR)*WORD(BBK_SCREEN_HEIGHT_ADDR));
    return (unsigned)((total+(total<0 ? 3 : 0))>>2);
}

static inline void clear_page(unsigned slot)
{
    WORD(WORD(slot))=~0u;
    volatile unsigned char *page=(volatile unsigned char *)WORD(slot);
    native_gui_hw_CopyBytes(page,page+4,BBK_LCD_PAGE_REMAINDER,0x77000000u);
}

FN(native_gui_DestroyIcon)
unsigned native_gui_DestroyIcon(int icon)
{
    volatile NativeIcon *record=(volatile NativeIcon*)(unsigned)icon;
    native_runtime_free((unsigned)record->and_bits);
    native_runtime_free((unsigned)record->xor_bits);
    native_runtime_free((unsigned)icon);
    return 1;
}

FN(native_gui_GetCurFont)
struct T_GUI_LogFont * native_gui_GetCurFont(int hdc)
{
    return (struct T_GUI_LogFont *)WORD(HDC_BASE(hdc)+BBK_DC_AT(font));
}

FN(native_gui_GetLogFontInfo)
void native_gui_GetLogFontInfo(int hdc,struct T_GUI_LogFont *out)
{
    native_runtime_memcpy((unsigned)out,WORD(HDC_BASE(hdc)+BBK_DC_AT(font)),sizeof(*out));
}

FN(native_gui_GetLastTextOutPos)
void native_gui_GetLastTextOutPos(int hdc,T_GUI_Point *out)
{
    unsigned dc=HDC_BASE(hdc);
    int x=(int)WORD(dc+BBK_DC_AT(text_x));
    int y=(int)WORD(dc+BBK_DC_AT(text_y));
    out->x=x;
    out->y=y;
}

FN(native_gui_GetHdcFont)
unsigned char native_gui_GetHdcFont(void)
{
    return BBK_LAST_HDC_FONT;
}

FN(native_gui_GetScrWidth)
unsigned short native_gui_GetScrWidth(void)
{
    return *(volatile unsigned short *)BBK_SCREEN_WIDTH_ADDR;
}

FN(native_gui_GetScrHeight)
unsigned short native_gui_GetScrHeight(void)
{
    return *(volatile unsigned short *)BBK_SCREEN_HEIGHT_ADDR;
}

FN(native_gui_GetLandscape)
int native_gui_GetLandscape(void)
{
    /* The factory entry loads zero and immediately returns. */
    return 0;
}

FN(native_gui_GetBacklightStatus)
unsigned native_gui_GetBacklightStatus(void)
{
    return (int)native_status_lighting.backlight.word;
}

FN(native_gui_ClrScr)
void native_gui_ClrScr(void)
{
    /* Each 160 x 240 page holds four 2-bit pixels per byte.
     * The source and destination of the repeating white fill overlap. */
    if (WORD(BBK_LCD_SHADOW_ENABLED_ADDR)) clear_page(BBK_LCD_SHADOW_ADDR);
    clear_page(BBK_LCD_FRONT_ADDR);
}

FN(native_gui_SysBltFrame)
void native_gui_SysBltFrame(int hdc,unsigned char *source)
{
    unsigned dc=HDC_BASE(hdc);
    if (WORD(BBK_LCD_SHADOW_ENABLED_ADDR)) {
        unsigned count=screen_bytes();
        native_gui_hw_CopyBytes(source,(volatile unsigned char *)WORD(BBK_LCD_SHADOW_ADDR),count,0x77000000u);
    }
    unsigned gc=WORD(dc+BBK_DC_PREFIX(gc));
    unsigned count=screen_bytes();
    native_gui_hw_CopyBytes(source,(volatile unsigned char *)WORD(gc+offsetof(struct raster_gc,pixels)),count,0x77000000u);
}

/* The runtime copy owns initial values; these sections add no file bytes.
 * The last font type is one byte. The next three bytes are not claimed. */
__attribute__((used,aligned(4),section(".bss.native_gui_input_driver_pointer")))
__typeof__(native_gui_input_driver_pointer) native_gui_input_driver_pointer;
_Static_assert(sizeof(native_gui_input_driver_pointer)==4,"native_gui_input_driver_pointer RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_screen_width")))
volatile int native_gui_screen_width;
_Static_assert(sizeof(native_gui_screen_width)==4,"native_gui_screen_width RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_screen_height")))
volatile int native_gui_screen_height;
_Static_assert(sizeof(native_gui_screen_height)==4,"native_gui_screen_height RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_font_last_hdc_font")))
TextLogFont * native_gui_font_last_hdc_font;
_Static_assert(sizeof(native_gui_font_last_hdc_font)==4,"native_gui_font_last_hdc_font RAM extent");
__attribute__((used,aligned(1),section(".bss.native_gui_font_last_type")))
unsigned char native_gui_font_last_type;
_Static_assert(sizeof(native_gui_font_last_type)==1,"native_gui_font_last_type RAM extent");
