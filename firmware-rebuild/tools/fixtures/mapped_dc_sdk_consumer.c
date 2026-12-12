#define DL_DOWN
#include "sysCOMM.h"
#include "ros33/ros33.h"
#include "sysGUI.h"
#include "RT_table/RT_GUI.h"
typedef __typeof__(((T_GUI_RelocationTable*)0)->SetViewportExt) sdk_point_setter;
_Static_assert(__builtin_types_compatible_p(sdk_point_setter,__typeof__(((T_GUI_RelocationTable*)0)->SetViewportOrg)),"SDK setters share exact contract");
_Static_assert(__builtin_types_compatible_p(sdk_point_setter,__typeof__(((T_GUI_RelocationTable*)0)->SetWindowExt)),"SDK setters share exact contract");
_Static_assert(__builtin_types_compatible_p(sdk_point_setter,__typeof__(((T_GUI_RelocationTable*)0)->SetWindowOrg)),"SDK setters share exact contract");
void mapped_sdk_consume(sdk_point_setter selected,T_GUI_HDC dc,T_GUI_Point *point)
{ selected(dc,point); }
