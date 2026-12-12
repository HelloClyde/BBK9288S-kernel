#define DL_DOWN
#include "sysCOMM.h"
#include "ros33/ros33.h"
#include "ros33/itron.h"
#include "sysGUI.h"
#define O(T,f) __builtin_offsetof(T,f)
#define TYPE(T,f,F) _Static_assert(__builtin_types_compatible_p(__typeof__(((T*)0)->f),F),#f)
_Static_assert(sizeof(T_WORD)==4&&sizeof(T_GUI_PIXEL)==4&&sizeof(void*)==4,"C33 ABI");
_Static_assert(sizeof(T_GUI_COLOR)==4&&sizeof(T_GAL_GraphicContext)==172,"SDK records");
_Static_assert(O(T_GAL_GraphicContext,PutHLine)==120&&O(T_GAL_GraphicContext,GetHLine)==124,"HLine");
_Static_assert(O(T_GAL_GraphicContext,PutVLine)==132&&O(T_GAL_GraphicContext,GetVLine)==136,"VLine");
_Static_assert(O(T_GAL_GraphicContext,GetBox)==148&&O(T_GAL_GraphicContext,PutImageArea)==164,"GC transfer");
TYPE(T_GAL_GraphicContext,PutHLine,void(*)(T_GAL_pGC,int,int,int,void*));
TYPE(T_GAL_GraphicContext,GetHLine,void(*)(T_GAL_pGC,int,int,int,void*));
TYPE(T_GAL_GraphicContext,PutVLine,void(*)(T_GAL_pGC,int,int,int,void*));
TYPE(T_GAL_GraphicContext,GetVLine,void(*)(T_GAL_pGC,int,int,int,void*));
TYPE(T_GAL_GraphicContext,GetBox,void(*)(T_GAL_pGC,int,int,int,int,void*,int));
TYPE(T_GAL_GraphicContext,PutImageArea,int(*)(T_GAL_pGC,unsigned,unsigned,unsigned,unsigned,unsigned char*,int,int,int));
TYPE(T_GAL_Output,GetPalette,int(*)(T_GAL_pGC,int,int,T_GUI_COLOR*));
TYPE(T_GAL_Output,SetPalette,int(*)(T_GAL_pGC,int,int,T_GUI_COLOR*));
TYPE(T_GAL_Output,GetBox,int(*)(T_GAL_pGC,int,int,int,int,void*));
TYPE(T_GAL_Output,PutHLine,int(*)(T_GAL_pGC,int,int,int,void*));
TYPE(T_GAL_Output,GetHLine,int(*)(T_GAL_pGC,int,int,int,void*));
TYPE(T_GAL_Output,PutVLine,int(*)(T_GAL_pGC,int,int,int,void*));
TYPE(T_GAL_Output,GetVLine,int(*)(T_GAL_pGC,int,int,int,void*));
TYPE(T_GAL_Output,PutImageArea,int(*)(T_GAL_pGC,int,int,int,int,unsigned char*));
TYPE(T_GAL_Output,PutSubImageArea,int(*)(T_GAL_pGC,int,int,int,int,unsigned char*,int,int));
#define KEEP __attribute__((used,noinline))
KEEP int sdk_gc_PutHLine(T_GAL_pGC g,int x,int y,int w,void *b){g->PutHLine(g,x,y,w,b);return 0;}
KEEP int sdk_gc_GetHLine(T_GAL_pGC g,int x,int y,int w,void *b){g->GetHLine(g,x,y,w,b);return 0;}
KEEP int sdk_gc_PutVLine(T_GAL_pGC g,int x,int y,int h,void *b){g->PutVLine(g,x,y,h,b);return 0;}
KEEP int sdk_gc_GetVLine(T_GAL_pGC g,int x,int y,int h,void *b){g->GetVLine(g,x,y,h,b);return 0;}
KEEP int sdk_gc_GetBox(T_GAL_pGC g,int x,int y,int w,int h,void *b,int pitch){g->GetBox(g,x,y,w,h,b,pitch);return 0;}
KEEP int sdk_gc_PutImageArea(T_GAL_pGC g,unsigned x,unsigned y,unsigned w,unsigned h,unsigned char *b,int px,int py,int pitch){return g->PutImageArea(g,x,y,w,h,b,px,py,pitch);}
KEEP int sdk_gal_GetPalette(T_GAL_pGC g,int first,int n,T_GUI_COLOR *c){return fnGAL_GetPalette(g,first,n,c);}
KEEP int sdk_gal_SetPalette(T_GAL_pGC g,int first,int n,T_GUI_COLOR *c){return fnGAL_SetPalette(g,first,n,c);}
KEEP int sdk_gal_GetBox(T_GAL_pGC g,int x,int y,int w,int h,void *b){return fnGAL_GetBox(g,x,y,w,h,b);}
KEEP int sdk_gal_PutHLine(T_GAL_pGC g,int x,int y,int w,void *b){return fnGAL_PutHLine(g,x,y,w,b);}
KEEP int sdk_gal_GetHLine(T_GAL_pGC g,int x,int y,int w,void *b){return fnGAL_GetHLine(g,x,y,w,b);}
KEEP int sdk_gal_PutVLine(T_GAL_pGC g,int x,int y,int h,void *b){return fnGAL_PutVLine(g,x,y,h,b);}
KEEP int sdk_gal_GetVLine(T_GAL_pGC g,int x,int y,int h,void *b){return fnGAL_GetVLine(g,x,y,h,b);}
KEEP int sdk_gal_PutImageArea(T_GAL_pGC g,int x,int y,int w,int h,unsigned char *b){return fnGAL_PutImageArea(g,x,y,w,h,b);}
KEEP int sdk_gal_PutSubImageArea(T_GAL_pGC g,int x,int y,int w,int h,unsigned char *b,int dx,int dy){return fnGAL_PutSubImageArea(g,x,y,w,h,b,dx,dy);}
KEEP void sdk_palette_callback(T_GAL_pGC g,int first,int n,T_GUI_COLOR *c)
{volatile unsigned *o=(void*)0x26d1000u;o[0]=(unsigned)g;o[1]=(unsigned)first;o[2]=(unsigned)n;o[3]=(unsigned)c;}
