/* SPDX-License-Identifier: Apache-2.0 - original ComboBox and single-line edit class lifecycle. */
#include "native_builtin_control_classes.h"
#include "native_rom_tail_views.h"
#include "native_combo_edit.h"
#include "basic_controls_abi.h"
#include "native_runtime_bytes.h"
CE_FN(native_gui_combobox_register)
int native_gui_combobox_register(void)
{
    BasicClassInfo info;
    /* The original leaves additional_data+20 at its previous stack value.
     * Explicit0 is a documented correction; tail0 remains the strict domain. */
    native_runtime_memset((unsigned)&info,0,sizeof(info));
    info.name=BBK_ROM_EDIT(combo_class);info.background=native_gui_GetSysPixelIndex(8);
    info.callback=native_gui_combobox_proc;
    return native_gui_class_register(&info)==0;
}
CE_FN(native_gui_combobox_unregister)
int native_gui_combobox_unregister(void)
{return (int)native_gui_UnregisterWindowClass((const signed char *)BBK_ROM_EDIT(combo_class));}
CE_FN(native_gui_edit_register)
int native_gui_edit_register(void)
{
    BasicClassInfo info;native_runtime_memset((unsigned)&info,0,sizeof(info));
    info.name=BBK_ROM_EDIT(edit_class);info.background=native_gui_GetSysPixelIndex(15);
    info.callback=native_gui_edit_proc;
    if(native_gui_class_register(&info))return 0;
    info.name=BBK_ROM_EDIT(single_line_class);
    return native_gui_class_register(&info)==0;
}
/* Exact bootstrap end2 references this original one-RET entry. Its result is
 * not consumed. A C void no-op does not invent an int result from old R4. */
CE_FN(native_gui_edit_unregister)
void native_gui_edit_unregister(void){}
