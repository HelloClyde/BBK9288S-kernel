/* SPDX-License-Identifier: Apache-2.0 - control drawing composition, final raster boundary explicit. */
#include "native_combo_edit.h"
#include "basic_controls_abi.h"
void native_gui_backend_SelectClipRect(volatile DC*,const volatile native_gui_rectangle*);
static int add(int a,int b){return (int)((unsigned)a+(unsigned)b);}
static int subtract(int a,int b){return (int)((unsigned)a-(unsigned)b);}
CE_FN(native_gui_combobox_draw_button)
int native_gui_combobox_draw_button(unsigned window,unsigned dc)
{
    volatile ce_control *first=(volatile ce_control*)native_gui_internal_ControlByKind(window);
    volatile ce_combo_state *first_state=(volatile ce_combo_state*)first->state;
    volatile ce_control *second=(volatile ce_control*)native_gui_internal_ControlByKind(window);
    volatile ce_combo_state *second_state=(volatile ce_combo_state*)second->state;
    int x=second_state->button_left,y=second_state->button_top;
    /* Original computes unused width/height locals; keep its volatile field
     * reads. The actual six-argument bitmap API takes zero width/height. */
    int width=subtract(second_state->button_right,x);
    int height=subtract(second_state->button_bottom,y);
    (void)width;(void)height;
    const unsigned char *bitmap=first_state->bitmap;
    combo_edit_backend_PutImageArea(dc,x,add(y,1),0,0,bitmap);return 1;
}
CE_FN(native_gui_edit_clear_background)
void native_gui_edit_clear_background(unsigned window,unsigned style,unsigned dc,const native_gui_rectangle *clip)
{
    volatile ce_edit_state *state=(volatile ce_edit_state*)combo_edit_backend_GetAdditionalData2(window);
    unsigned own=0;
    if(!dc){dc=(unsigned)native_gui_GetClientDC(window);own=1;}
    native_gui_rectangle client;native_gui_GetClientRect(window,(unsigned*)&client);
    if(clip)native_gui_backend_SelectClipRect((volatile DC*)dc,clip);
    unsigned color=native_gui_GetSysPixelIndex((style&0x04000000u)?8:15);
    native_gui_SetBrushColor(dc,color);
    native_gui_backend_BasicFillBox((int)(dc),client.left,client.top,
        add(subtract(client.right,client.left),1),add(subtract(client.bottom,client.top),1));
    if(style&0x1000u){
        color=native_gui_GetSysPixelIndex(16);native_gui_SetPenColor(dc,color);
        int y=add(native_gui_edit_font_height(window),state->top_margin);
        int width=subtract(subtract(subtract(client.right,client.left),subtract(state->left_margin,1)),state->right_margin);
        combo_edit_backend_DrawHVDotLine(dc,state->left_margin,add(y,1),width,1);
    }
    if(own)native_gui_ReleaseDC((volatile struct native_gui_device_context*)dc);
}
