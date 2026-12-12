#ifndef GUI_MENU_RECORDS_H
#define GUI_MENU_RECORDS_H
#include "native_gui_menu_lifecycle.h"
#include "native_runtime.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define MWORD(a,n) (*(volatile unsigned*)((unsigned)(a)+(unsigned)(n)))
static inline int menu_kind(unsigned m){return *(volatile short*)m;}
static inline int menu_subkind(unsigned m){return *(volatile short*)(m+2u);}
static inline volatile native_gui_menu_item *item(unsigned a){return(volatile native_gui_menu_item*)a;}
static inline volatile native_gui_menu_item *children(unsigned m)
{return item(MWORD(m,menu_subkind(m)==33?16:36));}
static inline int owns_text(unsigned type){return type==0||type==0x10000;}
unsigned native_gui_block_alloc(unsigned);
void native_gui_block_free(unsigned,unsigned);
unsigned native_gui_caption_alloc(int);
void native_gui_caption_free(unsigned);
unsigned native_gui_internal_CheckedMainWindow(unsigned);
static inline void copy_item_fields(volatile native_gui_menu_item *m,T_GUI_MenuItemInfo *info)
{
    m->flags=info->type;m->state=info->state;m->id=(unsigned)info->id;
    m->image_a=info->hBmpChecked;m->image_b=info->hBmpUnchecked;
    m->submenu=(unsigned)info->ItemData;
}
static inline void copy_item_text(volatile native_gui_menu_item *m,T_GUI_MenuItemInfo *info)
{
    if(owns_text(info->type)){
        unsigned p=native_gui_caption_alloc((int)native_runtime_strlen((unsigned)info->TypeData));
        m->text=(const signed char*)p;native_runtime_strcpy(p,(unsigned)info->TypeData);
    }else m->text=(const signed char*)(unsigned)info->TypeData;
}
#endif
