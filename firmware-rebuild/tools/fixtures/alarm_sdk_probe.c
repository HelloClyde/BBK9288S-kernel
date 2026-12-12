/* Actual pinned SDK source contract and exact int(void) table call. */
#define DL_DOWN
#include "sysCOMM.h"
#include "ros33/ros33.h"
#include "ros33/itron.h"
#include "sysGUI.h"
#include "RT_table/RT_GUI.h"
#include <stddef.h>
extern int alarm_service_type(void);
_Static_assert(__builtin_types_compatible_p(T_WORD,int),"SDK signed T_WORD32");
_Static_assert(sizeof(T_WORD)==4,"SDK 32bit result");
_Static_assert(__builtin_types_compatible_p(__typeof__(((T_GUI_RelocationTable*)0)->GetNewestAlarmInfo),__typeof__(&alarm_service_type)),"actual SDK int(void)");
_Static_assert(offsetof(T_GUI_RelocationTable,GetNewestAlarmInfo)==0x688,"exact SDK slot20009AC");
int alarm_probe_SDK_GetNewest(T_GUI_RelocationTable *table){return table->GetNewestAlarmInfo();}
