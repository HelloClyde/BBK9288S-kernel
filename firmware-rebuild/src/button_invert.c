#include "basic_controls_abi.h"
FN(native_gui_button_InvertBox)
void native_gui_button_InvertBox(u32 dc,int x,int y,int width,int height)
{
    int point[2]={x,y};native_gui_LPtoSP(dc,point);int screen_x=point[0],screen_y=point[1];unsigned mask=255;
    volatile GALPrefix *gal=native_gui_gal_output;
    if(gal->bytes==1){unsigned bits=(unsigned)gal->bits;if(bits>8)return;mask=(unsigned char)~(unsigned char)(255u<<bits);}
    unsigned size=(unsigned)width*(unsigned)height*(unsigned)native_gui_gal_output->bytes;
    u32 buffer=native_runtime_malloc(size);if(!buffer)return;
    native_gui_backend_BasicSaveScreen(screen_x,screen_y,width,height,buffer);
    volatile u8 *p=(void*)buffer;for(int i=0;i<(int)size;i=add32(i,1))p[i]=(u8)(p[i]^mask);
    native_gui_backend_BasicPutSaved((volatile DC*)dc,0,0,width,height,buffer);native_runtime_free(buffer);
}
