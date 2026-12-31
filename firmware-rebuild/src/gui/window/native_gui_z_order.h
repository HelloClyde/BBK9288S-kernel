/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_Z_ORDER_H
#define NATIVE_GUI_Z_ORDER_H
typedef struct ZNode {unsigned window;struct ZNode *link;} ZNode;
typedef struct {unsigned count,heap;ZNode *root;} ZList;
_Static_assert(sizeof(ZNode)==8 && sizeof(ZList)==12 && __builtin_offsetof(ZList,root)==8,"native z-order roots");
_Static_assert(__builtin_offsetof(ZNode,window)==0 && __builtin_offsetof(ZNode,link)==4 &&
               __builtin_offsetof(ZList,heap)==4,"z-order record words");
extern volatile ZList native_gui_z_normal,native_gui_z_topmost;
#endif
