/* Original class registrations with explicit deterministic additional-data0.
 * Factory strict equality domain fixes its unwritten local additional word0;
 * nonzero old-stack differences are retained as an explicit correction. */
#include "basic_controls_abi.h"
FN(native_gui_button_register)
unsigned native_gui_button_register(void)
{
    volatile BasicClassInfo info;info.name=(u32)native_gui_button_class_name;info.mask=0;info.style=0;info.additional_data=0;
    info.background=native_gui_backend_BasicSystemColor(33);info.callback=native_gui_button_proc;
    return native_gui_class_register(&info)==0;
}
FN(native_gui_button_unregister)
u32 native_gui_button_unregister(void)
{return native_gui_UnregisterWindowClass((u32)native_gui_button_class_name);}
FN(native_gui_static_register)
unsigned native_gui_static_register(void)
{
    volatile BasicClassInfo info;info.name=(u32)native_gui_static_class_name;info.mask=0;info.style=0;info.additional_data=0;
    info.background=native_gui_backend_BasicSystemColor(33);info.callback=native_gui_static_proc;
    return native_gui_class_register(&info)==0;
}
FN(native_gui_static_unregister)
void native_gui_static_unregister(void){}
