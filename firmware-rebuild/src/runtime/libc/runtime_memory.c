/* SPDX-License-Identifier: Apache-2.0
 * Byte-wise factory semantics, including overlap and search quirks. */
#include "native_runtime.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define BYTE(a) (*(volatile native_u8*)(a))
#define WORD(a) (*(volatile unsigned*)(a))
FN(native_heap_shift_lower)
unsigned native_heap_shift_lower(native_addr32 target,unsigned count)
{
    native_addr32 source=target+8;unsigned last;
    do{last=WORD(source);WORD(target)=last;last=WORD(source+4);WORD(target+4)=last;source+=8;target+=8;}while(--count);
    return last;
}
FN(native_heap_shift_higher)
unsigned native_heap_shift_higher(native_addr32 target,unsigned count)
{
    target+=4;native_addr32 source=target-8;unsigned last;
    do{last=WORD(source);WORD(target)=last;source-=4;target-=4;last=WORD(source);WORD(target)=last;source-=4;target-=4;}while(--count);
    return last;
}
FN(native_runtime_zero_bytes)
unsigned native_runtime_zero_bytes(native_addr32 target,unsigned count)
{
    do{BYTE(target++)=0;}while(--count);return 0;
}
FN(native_runtime_strlen)
unsigned native_runtime_strlen(native_addr32 text)
{
    unsigned length=~0u;native_u8 ch;
    do{ch=BYTE(text++);++length;}while(ch);return length;
}
FN(native_runtime_strcpy)
native_addr32 native_runtime_strcpy(native_addr32 target,native_addr32 source)
{
    native_addr32 result=target;native_u8 ch;
    do{ch=BYTE(source++);BYTE(target++)=ch;}while(ch);return result;
}
FN(native_runtime_memcpy)
native_addr32 native_runtime_memcpy(native_addr32 target,native_addr32 source,unsigned count)
{
    native_addr32 result=target;while(count--){native_u8 ch=BYTE(source++);BYTE(target++)=ch;}return result;
}
FN(native_runtime_strcat)
native_addr32 native_runtime_strcat(native_addr32 target,native_addr32 source)
{
    native_addr32 result=target;while(BYTE(target++)){}--target;native_u8 ch;
    do{ch=BYTE(source++);BYTE(target++)=ch;}while(ch);return result;
}
FN(native_runtime_strchr)
native_addr32 native_runtime_strchr(native_addr32 text,unsigned needle)
{
    native_u8 ch;
    do{ch=BYTE(text++);if(ch==needle)return text-1;}while(ch);return 0;
}
FN(native_runtime_strrchr)
native_addr32 native_runtime_strrchr(native_addr32 text,unsigned needle)
{
    native_addr32 last=0;native_u8 ch;
    do{ch=BYTE(text++);if(ch==needle)last=text-1;}while(ch);return last;
}
FN(native_runtime_strcmp)
int native_runtime_strcmp(native_addr32 first,native_addr32 second)
{
    native_u8 a,b;do{a=BYTE(first++);b=BYTE(second++);}while(a==b && b);return (int)a-(int)b;
}
FN(native_runtime_strncmp)
int native_runtime_strncmp(native_addr32 first,native_addr32 second,unsigned count)
{
    while(count--){native_u8 a=BYTE(first++),b=BYTE(second++);if(a!=b)return (int)a-(int)b;if(!b)break;}return 0;
}
FN(native_runtime_strncpy)
native_addr32 native_runtime_strncpy(native_addr32 target,native_addr32 source,unsigned count)
{
    native_addr32 result=target;
    while(count){native_u8 ch=BYTE(source++);BYTE(target++)=ch;--count;if(!ch){while(count--)BYTE(target++)=0;break;}}
    return result;
}
FN(native_runtime_strstr)
native_addr32 native_runtime_strstr(native_addr32 text,native_addr32 pattern)
{
    native_u8 first=BYTE(pattern++);native_addr32 rest=pattern;
    if(!first)return text;
    native_u8 ch=BYTE(text++);
    for(;;){
        if(ch!=first){if(!ch)return 0;ch=BYTE(text++);continue;}
        native_addr32 candidate=text-1;
        for(;;){
            native_u8 expected=BYTE(rest++);ch=BYTE(text++);
            if(!expected)return candidate;if(!ch)return 0;if(expected!=ch)break;
        }
        rest=pattern; /* Retry the current mismatch byte, not candidate+1. */
    }
}
FN(native_runtime_memmove)
native_addr32 native_runtime_memmove(native_addr32 target,native_addr32 source,unsigned count)
{
    native_addr32 result=target;
    if((int)target>(int)source){
        native_addr32 from=source+count-1,to=target+count-1;
        while((int)from>=(int)source){native_u8 ch=BYTE(from--);BYTE(to--)=ch;}
    }else while(count--){native_u8 ch=BYTE(source++);BYTE(target++)=ch;}
    return result;
}
