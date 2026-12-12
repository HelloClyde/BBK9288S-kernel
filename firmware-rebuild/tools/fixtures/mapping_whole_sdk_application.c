/* Genuine SDK application: selectors are read from the original GUI root.
 * No function/provider address is supplied as a consumer argument.
 */
#define DL_DOWN
#include "sysCOMM.h"
#include "ros33/ros33.h"
#include "sysGUI.h"
#include "RT_table/RT_GUI.h"

typedef struct {
    unsigned selector,table,field_address,target_address;
} mapped_whole_report;
typedef void (*mapped_sdk_setter)(T_GUI_HDC,T_GUI_Point *);
_Static_assert(sizeof(T_GUI_Point)==8,"actual SDK point two words");
_Static_assert(__builtin_types_compatible_p(mapped_sdk_setter,__typeof__(((T_GUI_RelocationTable*)0)->SetViewportExt)),"SDK ViewportExt nominal type");
_Static_assert(__builtin_types_compatible_p(mapped_sdk_setter,__typeof__(((T_GUI_RelocationTable*)0)->SetViewportOrg)),"SDK ViewportOrg nominal type");
_Static_assert(__builtin_types_compatible_p(mapped_sdk_setter,__typeof__(((T_GUI_RelocationTable*)0)->SetWindowExt)),"SDK WindowExt nominal type");
_Static_assert(__builtin_types_compatible_p(mapped_sdk_setter,__typeof__(((T_GUI_RelocationTable*)0)->SetWindowOrg)),"SDK WindowOrg nominal type");
_Static_assert(__builtin_offsetof(T_GUI_RelocationTable,SetViewportExt)==0x3b8 &&
    __builtin_offsetof(T_GUI_RelocationTable,SetViewportOrg)==0x3bc &&
    __builtin_offsetof(T_GUI_RelocationTable,SetWindowExt)==0x3c0 &&
    __builtin_offsetof(T_GUI_RelocationTable,SetWindowOrg)==0x3c4,"actual fixed SDK field selectors");
_Static_assert(sizeof(mapped_whole_report)==16,"test metadata four words");

static T_GUI_RelocationTable *mapped_gui(void)
{return *(T_GUI_RelocationTable *volatile*)0x2000204u;}

__attribute__((used,noinline))
void mapped_whole_consume(unsigned selector,T_GUI_HDC dc,T_GUI_Point *point,
                          volatile mapped_whole_report *report)
{
    T_GUI_RelocationTable *table=mapped_gui();
    report->selector=selector;report->table=(unsigned)table;
    switch(selector){
    case 0:
        report->field_address=(unsigned)&table->SetViewportExt;
        report->target_address=(unsigned)table->SetViewportExt;
        table->SetViewportExt(dc,point);break;
    case 1:
        report->field_address=(unsigned)&table->SetViewportOrg;
        report->target_address=(unsigned)table->SetViewportOrg;
        table->SetViewportOrg(dc,point);break;
    case 2:
        report->field_address=(unsigned)&table->SetWindowExt;
        report->target_address=(unsigned)table->SetWindowExt;
        table->SetWindowExt(dc,point);break;
    case 3:
        report->field_address=(unsigned)&table->SetWindowOrg;
        report->target_address=(unsigned)table->SetWindowOrg;
        table->SetWindowOrg(dc,point);break;
    }
}

__attribute__((used,noinline))
T_GUI_HDC mapped_whole_get_client_dc(T_GUI_HWND window)
{return mapped_gui()->GetClientDC(window);}
