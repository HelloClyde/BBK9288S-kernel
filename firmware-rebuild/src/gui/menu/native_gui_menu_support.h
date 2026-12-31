#ifndef NATIVE_GUI_MENU_SUPPORT_H
#define NATIVE_GUI_MENU_SUPPORT_H
#include "native_gui_extent.h"
int native_gui_GetSysCCharWidth(void);
void native_gui_GetSysTabbedTextExtent(const signed char*,T_GUI_Extent*);
void *native_gui_SaveCoveredScreenBox(int,int,int,int);
void native_gui_PutSavedBoxOnScreen(int,int,int,int,void*);
#endif
