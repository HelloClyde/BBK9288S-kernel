/* SPDX-License-Identifier: Apache-2.0
 * The registry explicitly terminates 15-byte name copies. This remains a
 * documented correction to the factory lookup path.
 */
#include "native_gui_rom_views.h"
#include "native_gui_control_messages.h"
#include "native_builtin_control_classes.h"
#include "native_subsystems.h"
#include "native_recovered_calls.h"
#define FN(n) __attribute__((section(".c_" #n)))
#include "native_gui_class_records.h"
#include "native_window_fields.h"
typedef native_gui_class_record class_record;
typedef struct native_gui_class_info class_info;
extern class_record *volatile native_gui_class_buckets[26];
extern native_addr32 native_runtime_malloc(unsigned);
extern void native_runtime_free(native_addr32);
#include "native_runtime_bytes.h"

FN(native_runtime_toupper)
int native_runtime_toupper(int value)
{
    int c=(signed char)value;
    return (unsigned)(c-'a')<=25 ? c-32 : c;
}
static inline void uppercase(char *name)
{
    for(unsigned i=0;name[i];++i)name[i]=(char)native_runtime_toupper((signed char)name[i]);
}
FN(native_gui_class_lookup)
native_addr32 native_gui_class_lookup(native_addr32 name)
{
    if(!name)return 0;
    /* The factory copies fifteen bytes without forcing byte 15 to NUL.
     * This candidate deliberately writes copy[15]=0 for deterministic safety. */
    char copy[16];native_runtime_strncpy((native_addr32)copy,name,15);copy[15]=0;
    if(!native_runtime_isalpha((unsigned)(int)(signed char)copy[0]))return 0;
    uppercase(copy);
    volatile class_record *node=native_gui_class_buckets[(signed char)copy[0]-'A'];
    while(node){
        if(!native_runtime_strcmp((native_addr32)node,(native_addr32)copy))return (native_addr32)node;
        node=node->next;
    }
    return 0;
}
FN(native_gui_class_info)
int native_gui_class_info(unsigned operation,volatile class_info *info)
{
    volatile class_record *node=(void *)native_gui_class_lookup(info->name);
    if(!node)return -8;
    if(operation==NATIVE_CLASS_GET_INFO){
        if(info->mask&BBK_COP_STYLE)info->style=node->style;
        if(info->mask&BBK_COP_BKCOLOR)info->background=node->background;
        if(info->mask&BBK_COP_WINPROC)info->callback=node->callback;
        if(info->mask&BBK_COP_ADDDATA)info->additional_data=node->additional_data;
    }else{
        if(info->mask&BBK_COP_STYLE)node->style=info->style;
        if(info->mask&BBK_COP_BKCOLOR)node->background=info->background;
        if(info->mask&BBK_COP_WINPROC)node->callback=info->callback;
        if(info->mask&BBK_COP_ADDDATA)node->additional_data=info->additional_data;
    }
    return 0;
}
FN(native_gui_class_register)
int native_gui_class_register(volatile class_info *info)
{
    char copy[16];native_runtime_strncpy((native_addr32)copy,info->name,16);
    if(!native_runtime_isalpha((unsigned)(int)(signed char)copy[0]))return -8;
    unsigned length=0;
    while(copy[length]){
        copy[length]=(char)native_runtime_toupper((signed char)copy[length]);
        if(++length>15)return -9;
    }
    unsigned bucket=(signed char)copy[0]-'A';
    volatile class_record *node=native_gui_class_buckets[bucket];
    while(node){
        if(!native_runtime_strcmp((native_addr32)copy,(native_addr32)node))return -8;
        node=node->next;
    }
    volatile class_record *head=native_gui_class_buckets[bucket];
    volatile class_record *record=(void *)native_runtime_malloc(sizeof(class_record));
    if(!record)return -10;
    record->next=0;
    native_runtime_strcpy((native_addr32)record,(native_addr32)copy);
    record->style=info->style;record->background=info->background;
    record->callback=info->callback;record->additional_data=info->additional_data;
    record->use_count=0;
    if(head){
        while(head->next)head=head->next;
        head->next=(class_record *)record;
    }else native_gui_class_buckets[bucket]=(class_record *)record;
    return 0;
}
FN(native_gui_class_unregister)
int native_gui_class_unregister(native_addr32 name)
{
    if(!name)return -8;
    char copy[16];native_runtime_strncpy((native_addr32)copy,name,15);copy[15]=0;
    if(!native_runtime_isalpha((unsigned)(int)(signed char)copy[0]))return -8;
    uppercase(copy);
    unsigned bucket=(signed char)copy[0]-'A';
    volatile class_record *node=native_gui_class_buckets[bucket];
    volatile class_record *head=node,*previous=node;
    /* Factory JREQ advances past equal names and selects the first unequal
     * name. This deliberately does not implement conventional unregister. */
    while(node && !native_runtime_strcmp((native_addr32)node,(native_addr32)copy)){
        previous=node;node=node->next;
    }
    if(!node || node->use_count)return -8;
    if(node==head)native_gui_class_buckets[bucket]=node->next;
    else previous->next=node->next;
    native_runtime_free((native_addr32)node);return 0;
}
FN(native_gui_class_clear_all)
unsigned native_gui_class_clear_all(void)
{
    for(unsigned i=0;i<26;++i){
        volatile class_record *node=native_gui_class_buckets[i];
        while(node){
            class_record *next=node->next;
            /* The original CALL is not delayed: it frees current, then
             * advances to the next value read before free. Roots remain. */
            native_runtime_free((native_addr32)node);node=next;
        }
    }
    return 26;
}
FN(native_gui_class_family_init)
unsigned native_gui_class_family_init(void)
{
    for(unsigned i=0;i<26;++i)native_gui_class_buckets[i]=0;
    if(!native_gui_static_register())return 0;
    if(!native_gui_button_register())return 0;
    if(!native_gui_edit_register())return 0;
    if(!native_gui_progressbar_register())return 0;
    if(!native_gui_listbox_register())return 0;
    if(!native_gui_multiedit_register())return 0;
    if(!native_gui_toolbar_register())return 0;
    if(!native_gui_combobox_register())return 0;
    if(!native_gui_treeview_register())return 0;
    return native_gui_gif_register()!=0;
}
FN(native_gui_class_family_terminate)
unsigned native_gui_class_family_terminate(void)
{
    native_gui_static_unregister();
    native_gui_button_unregister();
    native_gui_edit_unregister();
    native_gui_progressbar_unregister();
    native_gui_listbox_unregister();
    native_gui_multiedit_unregister();
    native_gui_toolbar_unregister();
    native_gui_combobox_unregister();
    native_gui_treeview_unregister();
    native_gui_gif_unregister();
    return native_gui_class_clear_all();
}
FN(native_gui_RegisterWindowClass)
unsigned native_gui_RegisterWindowClass(struct T_GUI_WndClass *info)
{return (unsigned)native_gui_SendMessage(0,BBK_MSG_REGISTERWNDCLASS,0,(native_addr32)info)==0;}
FN(native_gui_UnregisterWindowClass)
unsigned native_gui_UnregisterWindowClass(const signed char *name)
{return (unsigned)native_gui_SendMessage(0,BBK_MSG_UNREGISTERWNDCLASS,0,(native_addr32)name)==0;}
FN(native_gui_GetClassName)
native_addr32 native_gui_GetClassName(native_addr32 window)
{
    if(!window || *(volatile short *)GUI_WINDOW_ADDR(window,kind)==DESKTOP_MAIN_KIND)return (native_addr32)GUI_MAIN_CLASS;
    if(*(volatile short *)GUI_WINDOW_ADDR(window,kind)==DESKTOP_CONTROL_KIND)return *(volatile native_addr32 *)GUI_WINDOW_ADDR(window,link.control.class_record);
    return 0;
}

/* Existing GUI initialization owns all writes, including cold startup. */
__attribute__((used,aligned(4),section(".bss.native_gui_class_buckets")))
__typeof__(native_gui_class_buckets) native_gui_class_buckets;
_Static_assert(sizeof(native_gui_class_buckets)==104,"native_gui_class_buckets RAM extent");
