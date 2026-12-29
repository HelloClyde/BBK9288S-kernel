/* SPDX-License-Identifier: Apache-2.0 - complete Toolbar paint policies. */
#include "native_gui_toolbar.h"
static int bits(volatile DC *dc)
{
    volatile DC *actual=dc?dc:&native_gui_screen_dc;
    return native_gui_gal_output->bits_fn((struct T_GAL_GraphicContext*)actual->gc);
}
FN(native_gui_toolbar_ErasePressed)
void native_gui_toolbar_ErasePressed(unsigned window)
{
    unsigned state=native_gui_GetWindowAdditionalData2((int)window);
    volatile ToolbarItem *item=(volatile ToolbarItem*)native_gui_toolbar_FindPressed(state);
    if(!item)return;
    volatile DC *dc=native_gui_GetClientDC(window);
    unsigned color=native_gui_GetWindowBkColor(window);
    int left=item->bounds.left,right=item->bounds.right,top=item->bounds.top,bottom=item->bounds.bottom;
    native_gui_SetPenColor((unsigned)dc,color);
    native_gui_MoveTo((int)dc,left,bottom);native_gui_LineTo((int)dc,right,bottom);native_gui_LineTo((int)dc,right,top);
    native_gui_SetPenColor((unsigned)dc,color);
    native_gui_MoveTo((int)dc,left,bottom);native_gui_LineTo((int)dc,left,top);native_gui_LineTo((int)dc,right,top);
    native_gui_ReleaseDC(dc);
}
FN(native_gui_toolbar_DrawUp)
void native_gui_toolbar_DrawUp(unsigned window,unsigned item_address)
{
    volatile ToolbarItem *item=(volatile ToolbarItem*)item_address;
    volatile DC *dc=native_gui_GetClientDC(window);int depth=bits(dc);
    int left=item->bounds.left,right=item->bounds.right,top=item->bounds.top,bottom=item->bounds.bottom;
    native_gui_SetPenColor((unsigned)dc,native_gui_GetWindowElementColor(31));
    native_gui_MoveTo((int)dc,left,bottom);native_gui_LineTo((int)dc,right,bottom);native_gui_LineTo((int)dc,right,top);
    native_gui_SetPenColor((unsigned)dc,native_gui_GetWindowElementColor(depth==1?31:29));
    native_gui_MoveTo((int)dc,left,bottom);native_gui_LineTo((int)dc,left,top);native_gui_LineTo((int)dc,right,top);
    native_gui_ReleaseDC(dc);
}
FN(native_gui_toolbar_DrawDown)
void native_gui_toolbar_DrawDown(unsigned window,unsigned item_address)
{
    volatile ToolbarItem *item=(volatile ToolbarItem*)item_address;
    volatile DC *dc=native_gui_GetClientDC(window);int depth=bits(dc);
    int left=item->bounds.left,right=item->bounds.right,top=item->bounds.top,bottom=item->bounds.bottom;
    native_gui_SetPenColor((unsigned)dc,native_gui_GetWindowElementColor(depth==1?31:29));
    native_gui_MoveTo((int)dc,left,bottom);native_gui_LineTo((int)dc,right,bottom);native_gui_LineTo((int)dc,right,top);
    native_gui_SetPenColor((unsigned)dc,native_gui_GetWindowElementColor(31));
    native_gui_MoveTo((int)dc,left,bottom);native_gui_LineTo((int)dc,left,top);native_gui_LineTo((int)dc,right,top);
    native_gui_ReleaseDC(dc);
}
FN(native_gui_toolbar_Paint)
void native_gui_toolbar_Paint(unsigned window,unsigned dc_address,unsigned state_address)
{
    volatile ToolbarState *state=(volatile ToolbarState*)state_address;
    Rect client;native_gui_GetClientRect(window,(unsigned*)&client);
    T_GUI_Bitmap *background=state->background;
    if(background)native_gui_FillBoxWithBitmapPart((int)dc_address,0,0,client.right,client.bottom,
        background->wWidth,background->wHeight,background,0,0);
    unsigned color=native_gui_GetSysPixelIndex(15);
    native_gui_Draw3DDownThinFrame((int)dc_address,0,0,client.right,1,(int)color);
    color=native_gui_GetSysPixelIndex(15);
    native_gui_Draw3DDownThinFrame((int)dc_address,0,client.bottom-1,client.right,client.bottom,(int)color);
    for(volatile ToolbarItem *item=state->first;item;item=item->next){
        int left=item->bounds.left,top=item->bounds.top;
        switch(item->type){
        case BBK_TYPE_BARITEM:
            color=native_gui_GetSysPixelIndex(15);
            native_gui_Draw3DDownThinFrame((int)dc_address,left+3,2,left+5,client.bottom-2,(int)color);break;
        case BBK_TYPE_BMPITEM:
            native_gui_FillBoxWithBitmap((int)dc_address,left+2,top+2,item->bounds.right-left-4,item->bounds.bottom-top-4,item->bitmap);break;
        case BBK_TYPE_TEXTITEM:{
            const signed char *text=(const signed char*)item->caption;
            if(!text||!native_runtime_strlen((unsigned)text))break;
            native_gui_SetBkMode(dc_address,1);
            T_GUI_Extent extent;native_gui_GetTextExtent((int)dc_address,text,-1,&extent);
            int y=top+(state->height-extent.cy)/2;
            if(item->draw_disabled)native_gui_DisabledTextOut((int)dc_address,left+2,y,text);
            else native_gui_TextOutLen((int)dc_address,left+2,y,text,-1);
            break;
        }
        default:break;
        }
    }
}
