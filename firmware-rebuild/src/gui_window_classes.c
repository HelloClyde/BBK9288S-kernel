/* SPDX-License-Identifier: Apache-2.0
 * GUI class registry safety candidate: explicitly terminate 15-byte copies.
 * Explicit NUL termination is a documented deterministic correction.
 */
#include "native_subsystems.h"
#include "native_recovered_calls.h"
#define FN(n) __attribute__((section(".c_" #n)))
typedef struct class_record {
    char name[16];
    unsigned style,background;
    native_proc4 callback;
    unsigned additional_data,use_count;
    struct class_record *next;
} class_record;
typedef struct native_gui_class_info {
    native_addr32 name;
    unsigned mask,style,background;
    native_proc4 callback;
    unsigned additional_data;
} class_info;
_Static_assert(sizeof(class_record)==40 && offsetof(class_record,next)==36,"factory class record");
_Static_assert(sizeof(class_info)==24 && offsetof(class_info,callback)==16,"SDK class descriptor");
extern class_record *volatile native_gui_class_buckets[26];
extern const char native_gui_main_class_name[];
extern native_addr32 native_runtime_malloc(unsigned);
extern void native_runtime_free(native_addr32);
extern native_addr32 native_runtime_strncpy(native_addr32,native_addr32,unsigned);
extern native_addr32 native_runtime_strcpy(native_addr32,native_addr32);
extern int native_runtime_strcmp(native_addr32,native_addr32);
#define WIDGET(n) extern int native_gui_class_widget_init_##n(void); \
                  extern int native_gui_class_widget_end_##n(void);
extern unsigned native_gui_class_widget_init_0(void),native_gui_class_widget_init_1(void);
extern void native_gui_class_widget_end_0(void);
extern unsigned native_gui_class_widget_end_1(void);
extern int native_gui_class_widget_init_2(void);
extern void native_gui_class_widget_end_2(void);
WIDGET(3) WIDGET(4)
extern int native_gui_class_widget_init_5(void);
extern void native_gui_class_widget_end_5(void);
WIDGET(6) WIDGET(7) WIDGET(8) WIDGET(9)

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
    if(operation==1){
        if(info->mask&1)info->style=node->style;
        if(info->mask&4)info->background=node->background;
        if(info->mask&8)info->callback=node->callback;
        if(info->mask&16)info->additional_data=node->additional_data;
    }else{
        if(info->mask&1)node->style=info->style;
        if(info->mask&4)node->background=info->background;
        if(info->mask&8)node->callback=info->callback;
        if(info->mask&16)node->additional_data=info->additional_data;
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
    volatile class_record *record=(void *)native_runtime_malloc(40);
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
    if(!native_gui_class_widget_init_0())return 0;
    if(!native_gui_class_widget_init_1())return 0;
    if(!native_gui_class_widget_init_2())return 0;
    if(!native_gui_class_widget_init_3())return 0;
    if(!native_gui_class_widget_init_4())return 0;
    if(!native_gui_class_widget_init_5())return 0;
    if(!native_gui_class_widget_init_6())return 0;
    if(!native_gui_class_widget_init_7())return 0;
    if(!native_gui_class_widget_init_8())return 0;
    return native_gui_class_widget_init_9()!=0;
}
FN(native_gui_class_family_terminate)
unsigned native_gui_class_family_terminate(void)
{
    native_gui_class_widget_end_0();native_gui_class_widget_end_1();
    native_gui_class_widget_end_2();native_gui_class_widget_end_3();
    native_gui_class_widget_end_4();native_gui_class_widget_end_5();
    native_gui_class_widget_end_6();native_gui_class_widget_end_7();
    native_gui_class_widget_end_8();native_gui_class_widget_end_9();
    return native_gui_class_clear_all();
}
FN(native_gui_RegisterWindowClass)
unsigned native_gui_RegisterWindowClass(native_addr32 info)
{return (unsigned)native_gui_SendMessage(0,0x167,0,info)==0;}
FN(native_gui_UnregisterWindowClass)
unsigned native_gui_UnregisterWindowClass(native_addr32 name)
{return (unsigned)native_gui_SendMessage(0,0x168,0,name)==0;}
FN(native_gui_GetClassName)
native_addr32 native_gui_GetClassName(native_addr32 window)
{
    if(!window || *(volatile short *)(window+2)==0x11)return (native_addr32)native_gui_main_class_name;
    if(*(volatile short *)(window+2)==0x12)return *(volatile native_addr32 *)(window+216);
    return 0;
}
