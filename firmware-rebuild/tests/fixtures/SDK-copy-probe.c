#include "common/sysTypes.h"
#include "gui/guiCommon.h"
#include "gui/guiGal.h"
#define OFF(t,m,n) _Static_assert(__builtin_offsetof(t,m)==n,#m)
OFF(T_GAL_GraphicContext,Blit,140);OFF(T_GAL_GraphicContext,CopyBox,156);
OFF(T_GAL_Output,CopyBox,144);OFF(T_GAL_Output,CrossBlit,148);
_Static_assert(sizeof(T_WORD)==4 && ((T_WORD)-1)<0,"signed coordinates");
_Static_assert(__builtin_types_compatible_p(__typeof__(((T_GAL_pGC)0)->Blit),void(*)(T_GAL_pGC,int,int,int,int,T_GAL_pGC,int,int)),"Blit exact SDK method type");
_Static_assert(__builtin_types_compatible_p(__typeof__(((T_GAL_pGC)0)->CopyBox),void(*)(T_GAL_pGC,int,int,int,int,int,int)),"CopyBox exact SDK method type");
_Static_assert(__builtin_types_compatible_p(__typeof__(((T_GAL_Output*)0)->CopyBox),int(*)(T_GAL_pGC,int,int,int,int,int,int)),"GAL CopyBox exact SDK method type");
_Static_assert(__builtin_types_compatible_p(__typeof__(((T_GAL_Output*)0)->CrossBlit),int(*)(T_GAL_pGC,int,int,int,int,T_GAL_pGC,int,int)),"GAL CrossBlit exact SDK method type");
