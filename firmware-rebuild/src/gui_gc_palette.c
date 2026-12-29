/* Original default-palette construction; incoming palette arguments are unused. */
#include "native_gui_rom_views.h"
#include "gui_gc_lifecycle.h"
FN(native_gui_gal_SetColorfulPalette)
int native_gui_gal_SetColorfulPalette(SDKGC *handle)
{
 volatile GC *gc=(volatile GC*)handle;
 GCColor palette[256];unsigned length;
 int bpp=gc->bpp;
 if(bpp==1||bpp==2){
  length=1u<<(unsigned)bpp;unsigned step=length==2?255u:85u;
  for(unsigned i=0;i<length;++i)palette[i]=(GCColor){(u8)(i*step),(u8)(i*step),(u8)(i*step),0};
  palette[length]=palette[0];
 }else if(bpp==4){
  length=16;
  for(unsigned i=0;i<16;++i)palette[i]=(GCColor){GUI_SYSTEM_RGB[3*i],GUI_SYSTEM_RGB[3*i+1],GUI_SYSTEM_RGB[3*i+2],0};
  palette[16]=palette[0];
 }else if(bpp==8){
  length=256;
  for(unsigned i=0;i<255;++i)palette[i]=(GCColor){(u8)(i&0xe0u),(u8)((i&0x1cu)<<3),(u8)((i&3u)<<6),0};
  palette[255]=(GCColor){255,255,255,0};
 }else return 0;
 gc->set_palette((SDKGC*)gc,0,(int)length,palette);return 0;
}
