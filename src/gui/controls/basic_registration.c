/* Original class registrations with explicit deterministic additional-data0.
 * Factory strict equality domain fixes its unwritten local additional word0;
 * nonzero old-stack differences are retained as an explicit correction. */
#include "native_builtin_control_classes.h"
#include "basic_controls_abi.h"
#include "native_rom_tail.h"
FN(native_gui_button_register)
unsigned native_gui_button_register(void)
{
    volatile BasicClassInfo info;info.name=(u32)native_rom_input_resources.button_class;info.mask=0;info.style=0;info.additional_data=0;
    info.background=native_gui_GetWindowElementColor(33);info.callback=native_gui_button_proc;
    return native_gui_class_register(&info)==0;
}
FN(native_gui_button_unregister)
u32 native_gui_button_unregister(void)
{return native_gui_UnregisterWindowClass((const signed char *)native_rom_input_resources.button_class);}
FN(native_gui_static_register)
unsigned native_gui_static_register(void)
{
    volatile BasicClassInfo info;info.name=(u32)native_rom_progress_names.static_class;info.mask=0;info.style=0;info.additional_data=0;
    info.background=native_gui_GetWindowElementColor(33);info.callback=native_gui_static_proc;
    return native_gui_class_register(&info)==0;
}
FN(native_gui_static_unregister)
void native_gui_static_unregister(void){}
