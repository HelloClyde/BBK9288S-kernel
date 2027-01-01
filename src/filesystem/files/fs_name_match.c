/* SPDX-License-Identifier: Apache-2.0 - complete original DOS/OEM/UCS2 matcher. */
#include "fs_name_abi.h"
FN(native_fs_name_ascii_equal)
unsigned native_fs_name_ascii_equal(unsigned left,unsigned right)
{
    left&=255;right&=255;
    if(left-'a'<=25)left-=32;
    if(right-'a'<=25)right-=32;
    return left==right;
}
static __attribute__((always_inline)) inline int wide_end(const fn_u8 *name)
{ return !B(name)&&!B(name+1); }

FN(native_fs_name_match)
unsigned native_fs_name_match(const fn_u8 *pattern,const void *target,unsigned flags)
{
    const fn_u8 *name=target;
    if(!(flags&255)){
        while(B(pattern)){
            if(B(pattern)=='*'){
                do{++pattern;}while(B(pattern)=='*');
                if(!B(pattern))return 1;
                if(B(pattern)=='.'){
                    while(B(name)&&B(name)!='.')name+=B(name)>128?2:1;
                    if(!B(name))return !B(pattern+1)||B(pattern+1)=='*';
                    continue;
                }
                if(!B(name))return 0;
                do{
                    if(native_fs_name_match(pattern,name,0)==1)return 1;
                    name+=B(name)>128?2:1;
                }while(B(name));
                return 0;
            }
            if(B(pattern)=='?'){
                if(!B(name))return 0;
                ++pattern;name+=B(name)>128?2:1;continue;
            }
            if(B(pattern)=='.'&&B(pattern+1)=='*'&&!B(pattern+2))return 1;
            if(B(name)>128){
                if(B(pattern)!=B(name)||B(pattern+1)!=B(name+1))return 0;
                pattern+=2;name+=2;
            }else{
                if(native_fs_name_ascii_equal(B(pattern),B(name))!=1)return 0;
                ++pattern;++name;
            }
        }
        return !B(name);
    }
    unsigned matched_dot=0;
    while(B(pattern)){
        if(B(pattern)=='*'){
            do{++pattern;}while(B(pattern)=='*');
            if(!B(pattern))return 1;
            if(B(pattern)=='.'){
                const fn_u8 *last_dot=0;
                while(!wide_end(name)){
                    if(B(name)=='.'&&!B(name+1))last_dot=name;
                    name+=2;
                }
                if(!last_dot)return !B(pattern+1)||B(pattern+1)=='*';
                name=last_dot;continue;
            }
            if(wide_end(name))return 0;
            do{
                if(native_fs_name_match(pattern,name,1)==1)return 1;
                name+=2;
            }while(!wide_end(name));
            return 0;
        }
        if(B(pattern)=='?'){
            if(wide_end(name))return 0;
            ++pattern;name+=2;continue;
        }
        if(B(pattern)=='.'&&B(pattern+1)=='*'&&!B(pattern+2))return 1;
        if(B(pattern)=='.'&&B(name)=='.'&&!B(name+1))matched_dot=1;
        if(!B(name+1)){
            if(native_fs_name_ascii_equal(B(pattern),B(name))!=1)return 0;
            ++pattern;name+=2;
        }else{
            if(B(name)!=native_fs_oem_pair_low(B(pattern),B(pattern+1)))return 0;
            ++name;
            if(B(name)!=native_fs_oem_pair_high(B(pattern),B(pattern+1)))return 0;
            ++name;pattern+=2;
        }
    }
    /* The native wide path retains its DOS three-character-extension rule,
     * including this preceding-byte read. The caller supplies mapped prefix. */
    if(matched_dot && B(pattern-4)=='.')return 1;
    return wide_end(name);
}
