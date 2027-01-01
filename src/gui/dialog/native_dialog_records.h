/* SPDX-License-Identifier: Apache-2.0 */
#ifndef BBK_NATIVE_DIALOG_RECORDS_H
#define BBK_NATIVE_DIALOG_RECORDS_H
struct DialogTemplate {
    unsigned style,ex_style;
    int x,y,width,height;
    unsigned title,icon,menu;
    int count;
    unsigned controls;
    unsigned data;
};
struct DialogControl {
    unsigned class_name;
    unsigned style;
    int x,y,width,height,id;
    unsigned caption;
    unsigned data,ex_style;
};
struct Box {int left,top,right,bottom;};
_Static_assert(sizeof(struct DialogTemplate)==48 && sizeof(struct DialogControl)==40 && sizeof(struct Box)==16,"dialog records");
#endif
