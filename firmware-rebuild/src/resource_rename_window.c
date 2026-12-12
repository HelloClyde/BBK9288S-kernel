/* SPDX-License-Identifier: Apache-2.0 - actual byte/DBCS rename editor policy. */
#include "resource_manager_abi.h"
static void trim_initial_name(void)
{
    unsigned name=0x2307d48,length=native_runtime_strlen(name);
    if(length<=91)return;
    unsigned extension=0;
    if(RM_B(name+length-4u)=='.')extension=4;
    if(RM_B(name+length-3u)=='.')extension=3;
    if(RM_B(name+length-2u)=='.')extension=2;
    unsigned i=0;
    if(!extension){
        while(RM_B(name+i)){
            if((signed char)RM_B(name+i)<0){
                i+=2;if(i==91){RM_B(name+91)=0;return;}
                if(i>91){RM_B(name+i-2u)=0;return;}
            }else{
                ++i;if(i>90){RM_B(name+i)=0;return;}
            }
        }
        return;
    }
    unsigned limit=91u-extension;
    while(RM_B(name+i)){
        unsigned wide=(signed char)RM_B(name+i)<0;i+=wide?2u:1u;
        if(i<limit)continue;
        unsigned start=(wide && i>limit)?i-2u:i;
        for(unsigned j=0;j<extension;++j){
            /* Re-read the live length for every byte, as the original does;
             * this retains overlapping source/destination suffix order. */
            unsigned source=name+native_runtime_strlen(name)-extension+j;
            RM_B(name+start+j)=RM_B(source);
        }
        RM_B(name+start+extension)=0;return;
    }
}
static void get_editor_text(unsigned destination)
{native_gui_SendMessage(RM_W(0x23072bc),0x133,91,destination);}
static unsigned close_editor(unsigned window)
{
    get_editor_text(0x2307d48);
    unsigned accepted=0;
    if(native_runtime_strcmp(0x2307538,0x2307d48))
        accepted=RM_MESSAGE_BOX(window,0x22322a4,0x2231f34,2)==6;
    RM_B(0x2307fa0)=accepted;
    resource_backend_IME_Detach();native_gui_DestroyControl(RM_W(0x23072bc));
    native_gui_DestroyMainWindow(window);native_gui_PostQuitMessage(window);return 0;
}
RM_FN(native_resource_RenameWindowProc)
int native_resource_RenameWindowProc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    switch(message){
    case 0x60:{
        unsigned edit=native_gui_CreateWindowEx(0x2231f18,0x2231f20,0x48183000,0,101,0,0,159,116,window,0);
        RM_W(0x23072bc)=edit;if(edit==0xffffffffu)return edit;
        native_gui_SendMessage(edit,0xf0c5,91,1);
        if(native_runtime_strlen(0x2307d48)>91){
            RM_MESSAGE_BOX(window,0x2232258,0x2231f34,0x100000);trim_initial_name();
        }
        native_gui_SendMessage(RM_W(0x23072bc),0x134,0,0x2307d48);
        resource_backend_IME_SetMask(0xffff);resource_backend_IME_Enable(1);resource_backend_IME_Attach(window);
        native_gui_SetFocus(RM_W(0x23072bc));break;
    }
    case 0xb1:{volatile DC *dc=native_gui_BeginPaint(window);native_gui_EndPaint(window,dc);break;}
    case 1:native_gui_SendMessage(window,0xb1,0,0);break;
    case 0x120:
        if((unsigned short)wp==101){
            unsigned notification=wp>>16;
            if(notification==0x800)RM_MESSAGE_BOX(window,0x2232278,0x2231f34,0x100000);
            else if(notification==0x300){
                char text[600];get_editor_text((unsigned)text);unsigned bad=0;
                for(unsigned i=0;i<native_runtime_strlen((unsigned)text);++i){
                    unsigned c=(unsigned char)text[i];
                    if(c=='\\'||c=='/'||c==':'||c=='*'||c=='?'||c=='"'||c=='<'||c=='>'||c=='|'||c=='['||c==']'){bad=1;break;}
                }
                if(bad){
                    RM_MESSAGE_BOX(window,0x2232284,0x2231f34,0x100000);
                    native_gui_SendMessage(RM_W(0x23072bc),0x134,0,0x2307d48);
                }
                get_editor_text(0x2307d48);
            }
        }
        break;
    case 0x10:
        if((unsigned short)wp==1 || (unsigned short)wp==28)return close_editor(window);
        break;
    case 0x66:return close_editor(window);
    case 0x7fd:RM_HELP(window,0x22313dc);break;
    }
    return (unsigned)native_gui_DefaultMainWinProc(window,message,wp,lp);
}
