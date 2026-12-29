/* SPDX-License-Identifier: Apache-2.0 - native exact component matching. */
#include "native_fs_name_workspace.h"
#include "fs_first_abi.h"
static int separator(unsigned c){return c=='/' || c=='\\';}
FT_FN(native_fs_match_component)
ft_u32 native_fs_match_component(int drive,int root,volatile ft_lfn_cursor *cursor,ft_u32 entry,ft_u32 path)
{
    if((FT_B(entry+FS_SHORT(attributes))&FS_LFN_ATTRIBUTES)==FS_LFN_ATTRIBUTES)return 0;
    ft_u32 name=native_runtime_malloc(sizeof(NativeFatNameWorkspace));
    if(!name)return 0;
    native_runtime_memset(name,0,sizeof(NativeFatNameWorkspace));
    if((short)native_fs_lfn_materialize((short)drive,(signed char)root,cursor,entry,name)==1){
        ft_u32 text=path,wide=name;int equal=1;
        if(separator(FT_B(text)))while(separator(FT_B(text)))++text;
        while((FT_B(wide)||FT_B(wide+1)) && !(FT_B(wide)==255 && FT_B(wide+1)==255)){
            if(!FT_B(wide+1)&&FT_B(wide)<=128){
                if(native_fs_name_ascii_equal(FT_B(wide),FT_B(text))!=1){equal=0;break;}
                wide+=2;++text;
            }else{
                if(FT_B(wide)!=native_fs_oem_pair_low(FT_B(text),FT_B(text+1))){equal=0;break;}
                ++wide;++text;
                if(FT_B(wide)!=native_fs_oem_pair_high(FT_B(text-1),FT_B(text))){equal=0;break;}
                ++wide;++text;
            }
        }
        if(equal){
            unsigned c=FT_B(text);
            if(!c || separator(c)){
                if(c)++text;native_runtime_free(name);return text;
            }
        }
    }
    native_runtime_free(name);
    if(separator(FT_B(path))){++path;if(!FT_B(path))return 0;}
    ft_u32 short_text=entry;
    for(unsigned i=0;i<8;++i){
        unsigned actual=FT_B(short_text),requested=FT_B(path);
        if(native_fs_name_ascii_equal(actual,requested)!=1){
            if(actual!=' ' || (requested && requested!='.'&&!separator(requested)))return 0;
        }
        ++short_text;
        requested=FT_B(path);
        if(requested && requested!='.'&&!separator(requested))++path;
    }
    if(FT_B(path)=='.')++path;
    for(unsigned i=0;i<3;++i){
        unsigned actual=FT_B(short_text),requested=FT_B(path);
        if(native_fs_name_ascii_equal(actual,requested)!=1){
            if(actual!=' ' || (requested && !separator(requested)))return 0;
        }
        ++short_text;
        requested=FT_B(path);if(requested && !separator(requested))++path;
    }
    if(separator(FT_B(path)))return path+1;
    return FT_B(path)?0:path;
}
