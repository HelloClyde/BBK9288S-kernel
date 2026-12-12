/* SPDX-License-Identifier: Apache-2.0
 * Original screen stack, paint consumer and keyboard reset, complete bodies. */
#include "native_gui_system_actions.h"
#include "native_runtime.h"
#include "gui_lifecycle_input.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define U8(a) (*(volatile unsigned char*)(unsigned)(a))
#define U32(a) (*(volatile unsigned*)(unsigned)(a))
void native_gui_hw_CopyBytes(const volatile unsigned char*,volatile unsigned char*,unsigned,unsigned);
void native_gui_MemToScreen(int,int,int,int);
unsigned native_gui_TranslateMessage(native_message*);
int native_gui_DispatchMessage(native_message*);

FN(native_gui_SaveScreen)
unsigned char native_gui_SaveScreen(void)
{
    if(U8(0x23806a0)>9u)return 0;
    unsigned memory=native_runtime_malloc(9600);
    U32(0x2293340u+4u*U8(0x23806a0))=memory;
    if(!memory)return 0;
    unsigned orientation=U32(0x23806d0);
    unsigned slot=0x2293340u+4u*U8(0x23806a0);
    unsigned source=U32(orientation==1?0x2268098:0x226809c);
    unsigned destination=U32(slot);
    native_gui_hw_CopyBytes((const volatile unsigned char*)source,
        (volatile unsigned char*)destination,9600,0x77000000u);
    U8(0x23806a0)=(unsigned char)(U8(0x23806a0)+1u);
    return U8(0x23806a0);
}
FN(native_gui_RestoreScreen)
unsigned char native_gui_RestoreScreen(void)
{
    if(!U8(0x23806a0))return 0;
    U8(0x23806a0)=(unsigned char)(U8(0x23806a0)-1u);
    if(U32(0x23806d0)==1){
        unsigned source=U32(0x2293340u+4u*U8(0x23806a0));
        native_gui_hw_CopyBytes((const volatile unsigned char*)source,
            (volatile unsigned char*)U32(0x2268098),9600,0x77000000u);
        native_gui_MemToScreen(0,0,0,0);
    }else{
        unsigned source=U32(0x2293340u+4u*U8(0x23806a0));
        native_gui_hw_CopyBytes((const volatile unsigned char*)source,
            (volatile unsigned char*)U32(0x226809c),9600,0x77000000u);
    }
    native_runtime_free(U32(0x2293340u+4u*U8(0x23806a0)));
    /* Factory returns the old depth; the stored depth remains decremented. */
    return (unsigned char)(U8(0x23806a0)+1u);
}
FN(native_gui_WaitPainted)
int native_gui_WaitPainted(int window)
{
    native_message message;
    while(native_gui_internal_PollMessage(&message,(native_addr32)window)){
        native_gui_TranslateMessage(&message);
        native_gui_DispatchMessage(&message);
        if(message.message==0x143u)break;
    }
    return 0;
}
FN(native_gui_Sys_ClearRepeatMsg)
void native_gui_Sys_ClearRepeatMsg(void)
{
    U32(0x23806ac)=0;
    volatile unsigned char *keys=(volatile unsigned char*)native_gui_lifecycle_GetKeyboardState();
    for(unsigned i=0;i<=8;++i){keys[i]=0;U8(0x2293374u+i)=0;}
}
