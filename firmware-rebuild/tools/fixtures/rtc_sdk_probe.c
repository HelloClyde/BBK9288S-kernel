/* Pinned unmodified SDK types, actual indirect C33 call lowering. */
#define DL_DOWN
#include "sysCOMM.h"
#include "ros33/ros33.h"
#include "ros33/itron.h"
#include "sysGUI.h"
#include "RT_table/RT_GUI.h"
#include <stddef.h>
extern void rtc_set_type(TimeInfo,DateInfo);
extern void rtc_get_type(TimeInfo*,DateInfo*);
extern unsigned char rtc_week_type(void);
extern void rtc_disable_type(void);
_Static_assert(__builtin_types_compatible_p(__typeof__(((T_GUI_RelocationTable*)0)->SetCurrDateTime),__typeof__(&rtc_set_type)),"real SDK Set by-value");
_Static_assert(__builtin_types_compatible_p(__typeof__(((T_GUI_RelocationTable*)0)->GetCurrDateTime),__typeof__(&rtc_get_type)),"real SDK Get pointers");
_Static_assert(__builtin_types_compatible_p(__typeof__(((T_GUI_RelocationTable*)0)->GetWeek),__typeof__(&rtc_week_type)),"real SDK week byte return");
_Static_assert(__builtin_types_compatible_p(__typeof__(((T_GUI_RelocationTable*)0)->DisableAlarmTime),__typeof__(&rtc_disable_type)),"real SDK disable alarm");
_Static_assert(sizeof(TimeInfo)==8 && offsetof(TimeInfo,attr)==3 && offsetof(TimeInfo,millsec)==4 && offsetof(TimeInfo,dayfrom1900)==6,"TimeInfo8");
_Static_assert(sizeof(DateInfo)==6 && offsetof(DateInfo,year)==0 && offsetof(DateInfo,month)==2 && offsetof(DateInfo,day)==3 && offsetof(DateInfo,week)==4 && offsetof(DateInfo,reserved)==5,"DateInfo6");
_Static_assert(offsetof(T_GUI_RelocationTable,SetCurrDateTime)==0x578 && offsetof(T_GUI_RelocationTable,GetCurrDateTime)==0x57c && offsetof(T_GUI_RelocationTable,DisableAlarmTime)==0x584 && offsetof(T_GUI_RelocationTable,GetWeek)==0x588,"exact RTC GUI slots");
void rtc_probe_SDK_Set(T_GUI_RelocationTable *table,const TimeInfo *t,const DateInfo *d){table->SetCurrDateTime(*t,*d);}
void rtc_probe_SDK_Get(T_GUI_RelocationTable *table,TimeInfo *t,DateInfo *d){table->GetCurrDateTime(t,d);}
unsigned char rtc_probe_SDK_Week(T_GUI_RelocationTable *table){return table->GetWeek();}
void rtc_probe_SDK_Disable(T_GUI_RelocationTable *table){table->DisableAlarmTime();}
/* The SDK dummy alarm slot is NULL. This direct typed caller tests the real
 * adjacent private entry without inventing an SDK dispatch slot. */
void rtc_probe_Alarm(void(*entry)(TimeInfo),const TimeInfo *t){entry(*t);}
