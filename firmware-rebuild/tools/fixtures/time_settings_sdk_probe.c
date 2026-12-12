/* Real pinned SDK: source types and actual C33 aggregate lowering. */
#define DL_DOWN
#include "sysCOMM.h"
#include "ros33/ros33.h"
#include "ros33/itron.h"
#include "sysGUI.h"
#include "RT_table/RT_GUI.h"
#include <stddef.h>
extern int native_time_settings(int);
extern int native_time_settings_API(void);
extern int time_backend_GetNewestAlarmInfo(void);
extern void time_sdk_set_type(TimeInfo,DateInfo);
extern void time_sdk_get_type(TimeInfo*,DateInfo*);
_Static_assert(__builtin_types_compatible_p(PFUN,__typeof__(&native_time_settings)),"AppEntry PFUN int(int)");
_Static_assert(__builtin_types_compatible_p(__typeof__(((T_GUI_RelocationTable*)0)->Timesetup),__typeof__(&native_time_settings_API)),"Timesetup int(void) adapter");
_Static_assert(__builtin_types_compatible_p(__typeof__(((T_GUI_RelocationTable*)0)->SetCurrDateTime),__typeof__(&time_sdk_set_type)),"SDK Set two by-value aggregates");
_Static_assert(__builtin_types_compatible_p(__typeof__(((T_GUI_RelocationTable*)0)->GetCurrDateTime),__typeof__(&time_sdk_get_type)),"SDK Get two pointers");
_Static_assert(__builtin_types_compatible_p(__typeof__(((T_GUI_RelocationTable*)0)->GetNewestAlarmInfo),__typeof__(&time_backend_GetNewestAlarmInfo)),"separate native alarm service");
_Static_assert(sizeof(TimeInfo)==8 && offsetof(TimeInfo,millsec)==4 && offsetof(TimeInfo,dayfrom1900)==6,"TimeInfo8 actual SDK");
_Static_assert(sizeof(DateInfo)==6 && offsetof(DateInfo,year)==0 && offsetof(DateInfo,day)==3,"DateInfo6 actual SDK");
_Static_assert(offsetof(T_GUI_RelocationTable,Timesetup)==0x738,"exact GUI slot2000A5C");
typedef struct {TimeInfo time;DateInfo date;unsigned short ignored_tail;} physical_rtc_frame;
_Static_assert(sizeof(physical_rtc_frame)==16 && offsetof(physical_rtc_frame,date)==8,"stock physical stack layout");
void time_probe_SDK_Set(T_GUI_RelocationTable *table,const TimeInfo *t,const DateInfo *d){table->SetCurrDateTime(*t,*d);}
void time_probe_SDK_Get(T_GUI_RelocationTable *table,TimeInfo *t,DateInfo *d){table->GetCurrDateTime(t,d);}
void time_probe_Physical(void(*entry)(physical_rtc_frame),const TimeInfo *t,const DateInfo *d)
{
    physical_rtc_frame frame;frame.time=*t;frame.date=*d;frame.ignored_tail=0;entry(frame);
}
int time_probe_Timesetup(T_GUI_RelocationTable *table){return table->Timesetup();}
int time_probe_App(PFUN *slot,int parent){return (*slot)(parent);}
