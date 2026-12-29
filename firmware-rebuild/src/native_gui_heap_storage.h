/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_HEAP_STORAGE_H
#define NATIVE_GUI_HEAP_STORAGE_H
typedef struct native_gui_block_heap { unsigned unit_size;int count,cursor;unsigned arena; } BlockHeap;
_Static_assert(sizeof(BlockHeap)==16,"GUI fixed heap structure");
extern volatile BlockHeap native_gui_notify_heap;
extern volatile BlockHeap native_gui_menu_tracking_pool;
extern volatile BlockHeap native_gui_menu_bar_pool;
extern volatile BlockHeap native_gui_menu_item_pool;
#endif
