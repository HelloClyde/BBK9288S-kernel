/* SPDX-License-Identifier: Apache-2.0 - native menu allocation and lists. */
#include "gui_menu_records.h"
FN(native_gui_CreateMenu)
int native_gui_CreateMenu(void)
{
    unsigned m=native_gui_block_alloc(0x2292f18);
    if(!m)return 0;
    *(volatile short*)m=2;*(volatile short*)(m+2)=33;MWORD(m,16)=0;return(int)m;
}
FN(native_gui_CreatePopupMenu)
int native_gui_CreatePopupMenu(T_GUI_MenuItemInfo *info)
{
    unsigned m=native_gui_block_alloc(0x2292f28);if(!m)return 0;
    *(volatile short*)m=2;*(volatile short*)(m+2)=34;
    MWORD(m,40)=0;MWORD(m,36)=0;copy_item_fields(item(m),info);copy_item_text(item(m),info);return(int)m;
}
FN(native_gui_menu_InsertList)
int native_gui_menu_InsertList(volatile native_gui_menu_item *head,volatile native_gui_menu_item *node,int target,unsigned by_position)
{
    if(by_position){
        if(target==0){node->next=(native_gui_menu_item*)head;return 1;}
        int index=1;
        while(head->next){
            if(index==target){node->next=head->next;head->next=(native_gui_menu_item*)node;return 0;}
            head=head->next;index=(int)((unsigned)index+1u);
        }
    }else{
        if(head->id==(unsigned)target){node->next=(native_gui_menu_item*)head;return 1;}
        while(head->next){
            volatile native_gui_menu_item *next=head->next;
            if(next->id==(unsigned)target){head->next=(native_gui_menu_item*)node;node->next=(native_gui_menu_item*)next;return 0;}
            head=next;
        }
    }
    head->next=(native_gui_menu_item*)node;return 0;
}
FN(native_gui_InsertMenuItem)
int native_gui_InsertMenuItem(int handle,int target,unsigned by_position,T_GUI_MenuItemInfo *info)
{
    unsigned m=(unsigned)handle;if(menu_kind(m)!=2)return -3;
    unsigned p=native_gui_block_alloc(0x2292f28);if(!p)return -7;
    *(volatile short*)p=2;*(volatile short*)(p+2)=35;
    volatile native_gui_menu_item *node=item(p);copy_item_fields(node,info);node->next=0;
    node->private36=(unsigned)info->hSubMenu;copy_item_text(node,info);
    int sub=menu_subkind(m);
    if(sub!=33&&sub!=34)return -4;
    unsigned offset=sub==33?16u:36u;volatile native_gui_menu_item *head=item(MWORD(m,offset));
    if(!head||native_gui_menu_InsertList(head,node,target,by_position))MWORD(m,offset)=p;
    return 0;
}
FN(native_gui_menu_DestroyItem)
void native_gui_menu_DestroyItem(volatile native_gui_menu_item *m)
{
    volatile native_gui_menu_item *p=item(m->private36);
    while(p){volatile native_gui_menu_item *next=p->next;native_gui_menu_DestroyItem(p);p=next;}
    if(owns_text(m->flags))native_gui_caption_free((unsigned)m->text);
    native_gui_block_free(0x2292f28,(unsigned)m);
}
FN(native_gui_menu_RemoveList)
volatile native_gui_menu_item *native_gui_menu_RemoveList(volatile native_gui_menu_item *head,int target,unsigned by_position)
{
    if(!head)return head;
    if((by_position&&target==0)||(!by_position&&head->id==(unsigned)target)){
        volatile native_gui_menu_item *next=head->next;
        if(!head->private36)native_gui_menu_DestroyItem(head);
        return next;
    }
    volatile native_gui_menu_item *prior=head;int index=1;
    while(prior->next){
        volatile native_gui_menu_item *p=prior->next;
        if((by_position&&index==target)||(!by_position&&p->id==(unsigned)target)){
            prior->next=p->next;if(!p->private36)native_gui_menu_DestroyItem(p);return head;
        }
        prior=prior->next;index=(int)((unsigned)index+1u);
    }
    return head;
}
FN(native_gui_menu_DeleteList)
volatile native_gui_menu_item *native_gui_menu_DeleteList(volatile native_gui_menu_item *head,int target,unsigned by_position)
{
    if(!head)return head;
    if((by_position&&target==0)||(!by_position&&head->id==(unsigned)target)){
        volatile native_gui_menu_item *next=head->next;native_gui_menu_DestroyItem(head);return next;
    }
    volatile native_gui_menu_item *prior=head;int index=1;
    while(prior->next){
        volatile native_gui_menu_item *p=prior->next;
        if((by_position&&index==target)||(!by_position&&p->id==(unsigned)target)){
            prior->next=p->next;native_gui_menu_DestroyItem(p);return head;
        }
        prior=p;index=(int)((unsigned)index+1u);
    }
    return head;
}
FN(native_gui_RemoveMenu)
int native_gui_RemoveMenu(int handle,int target,unsigned flags)
{
    unsigned m=(unsigned)handle;if(menu_kind(m)!=2)return -3;
    int k=menu_subkind(m);if(k!=33&&k!=34)return -4;
    unsigned off=k==33?16u:36u;MWORD(m,off)=(unsigned)native_gui_menu_RemoveList(item(MWORD(m,off)),target,flags&0x400);return 0;
}
FN(native_gui_DeleteMenu)
int native_gui_DeleteMenu(int handle,int target,unsigned flags)
{
    unsigned m=(unsigned)handle;if(menu_kind(m)!=2)return -3;
    int k=menu_subkind(m);if(k!=33&&k!=34)return -4;
    unsigned off=k==33?16u:36u;MWORD(m,off)=(unsigned)native_gui_menu_DeleteList(item(MWORD(m,off)),target,flags&0x400);return 0;
}
FN(native_gui_DestroyMenu)
int native_gui_DestroyMenu(int handle)
{
    unsigned m=(unsigned)handle;if(menu_kind(m)!=2)return -3;
    if(menu_subkind(m)==33){
        volatile native_gui_menu_item *p=item(MWORD(m,16));
        while(p){volatile native_gui_menu_item *next=p->next;native_gui_menu_DestroyItem(p);p=next;}
        native_gui_block_free(0x2292f18,m);
    }else native_gui_menu_DestroyItem(item(m));
    return 0;
}
FN(native_gui_StripPopupHead)
int native_gui_StripPopupHead(int handle)
{
    unsigned m=(unsigned)handle;if(menu_kind(m)!=2||menu_subkind(m)!=34)return 0;
    unsigned first=MWORD(m,36);if(owns_text(MWORD(m,4)))native_gui_caption_free(MWORD(m,28));
    native_gui_block_free(0x2292f28,m);return(int)first;
}
