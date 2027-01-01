/* SPDX-License-Identifier: Apache-2.0
 * Scan-code lookup and synchronous character messages from the pinned ROM. */
#include "native_subsystems.h"
#include "native_key_tables.h"
#define FN(n) __attribute__((section(".c_" #n)))
extern unsigned native_gui_internal_KeyboardOverride(void),native_runtime_isalpha(unsigned);

FN(native_gui_internal_KeyToChar)
unsigned native_gui_internal_KeyToChar(native_message *message)
{
    volatile native_message *m=message;
    if(m->lp&0x30)return 0;
    if(native_gui_internal_KeyboardOverride())m->lp|=3;
    else m->lp&=0xfffffffc;
    if(m->wp>BBK_LAST_SCAN)return 0;
    unsigned bit100=(m->lp&0x100)!=0,bit80=(m->lp&0x80)!=0,low=(m->lp&3)!=0;
    unsigned key=m->wp;
    if(key<=BBK_LAST_PRIMARY_SCAN){
        unsigned alpha=native_runtime_isalpha((unsigned)(int)(signed char)BBK_KEY_MAP(keys)[key]);
        if(alpha)return bit100==low?BBK_KEY_MAP(keys)[m->wp]:BBK_KEY_MAP(modified)[m->wp];
        return low?BBK_KEY_MAP(modified)[m->wp]:BBK_KEY_MAP(keys)[m->wp];
    }
    return bit80==low?BBK_KEY_MAP(extended)[m->wp-BBK_LAST_PRIMARY_SCAN]:BBK_KEY_MAP(extended_modified)[m->wp-BBK_LAST_PRIMARY_SCAN];
}
FN(native_gui_TranslateMessage)
unsigned native_gui_TranslateMessage(native_message *message)
{
    volatile native_message *m=message;
    if(!m->window)return 0;
    if(m->message!=0x10 && m->message!=0x13)return 0;
    unsigned character=(native_u8)native_gui_internal_KeyToChar(message);
    if(!character)return 0;
    unsigned translated=m->message==0x13?0x14:0x11;
    native_gui_SendMessage(m->window,(int)translated,character,m->lp);
    return 1;
}
