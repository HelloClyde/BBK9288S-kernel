/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_CLASS_RECORDS_H
#define NATIVE_GUI_CLASS_RECORDS_H
#include "native_subsystems.h"

/* The caller supplies a name pointer and mask. Registry buckets contain
 * separate records with the uppercase name inline and no descriptor mask. */
struct native_gui_class_info {
    native_addr32 name;
    unsigned mask,style,background;
    native_proc4 callback;
    unsigned additional_data;
};
typedef struct native_gui_class_record {
    char name[16];
    unsigned style,background;
    native_proc4 callback;
    unsigned additional_data,use_count;
    struct native_gui_class_record *next;
} native_gui_class_record;

_Static_assert(sizeof(struct native_gui_class_info)==24 &&
               offsetof(struct native_gui_class_info,name)==0 &&
               offsetof(struct native_gui_class_info,mask)==4 &&
               offsetof(struct native_gui_class_info,style)==8 &&
               offsetof(struct native_gui_class_info,background)==12 &&
               offsetof(struct native_gui_class_info,callback)==16 &&
               offsetof(struct native_gui_class_info,additional_data)==20,
               "class registration and query descriptor");
_Static_assert(sizeof(native_gui_class_record)==40 &&
               offsetof(native_gui_class_record,name)==0 &&
               offsetof(native_gui_class_record,style)==16 &&
               offsetof(native_gui_class_record,background)==20 &&
               offsetof(native_gui_class_record,callback)==24 &&
               offsetof(native_gui_class_record,additional_data)==28 &&
               offsetof(native_gui_class_record,use_count)==32 &&
               offsetof(native_gui_class_record,next)==36,
               "class registry bucket entry");
#endif
