/* SPDX-License-Identifier: Apache-2.0
 * Player-specific list functions. The head argument is a context pointer,
 * but the original routines store tail updates via the active global. */
#include "native_mp3_playlist.h"
RM_FN(native_mp3_Append)
mp3_node native_mp3_Append(mp3_context c,const char *path)
{
    if(!path || !*path)return (mp3_node)-1;
    mp3_node head=c->head;
    mp3_node node=(mp3_node)native_runtime_malloc(sizeof *node);
    if(!node)return (mp3_node)-3;
    unsigned p=native_runtime_malloc(native_runtime_strlen((unsigned)path)+1u);
    node->payload_address=p;
    if(!p){
        native_runtime_free((unsigned)node);
        return (mp3_node)-3;
    }
    unsigned len=native_runtime_strlen((unsigned)path);
    native_runtime_memcpy(node->payload_address,(unsigned)path,len);
    len=native_runtime_strlen((unsigned)path);
    RM_B(node->payload_address+len)=0;
    node->link8=0;
    node->link12=0;
    node->eligible=1;
    if(!head)head=node;
    else{
        mp3_node tail=head;
        while(tail->link8)tail=tail->link8;
        tail->link8=node;
        node->link12=tail;
        MP3_MEDIA->tail=node;
    }
    MP3_MEDIA->tail=node;
    c->head=head;
    return node;
}

RM_FN(native_mp3_RemoveAt)
int native_mp3_RemoveAt(mp3_context c,unsigned index)
{
    if(!c)return -1;
    mp3_node head=c->head,node=head;
    unsigned i=0;
    do{
        mp3_node next=node->link8;
        if(!next){
            if(i<index)return -1;
            if(node==head){
                head=0;
                MP3_MEDIA->tail=0;
            }else{
                node->link12->link8=0;
                mp3_context active=MP3_MEDIA;
                active->tail=node->link12;
            }
            c->head=head;
            native_runtime_free(node->payload_address);
            native_runtime_free((unsigned)node);
            return 0;
        }
        node=next;
        ++i;
    }while(i<=index);
    if(node==c->head){
        head=node->link8;
        head->link12=0;
    }else{
        node=node->link12;
        if(node==head){
            head=head->link8;
            head->link12=0;
        }else{
            mp3_node previous=node->link12;
            previous->link8=node->link8;
            mp3_node next=node->link8;
            next->link12=node->link12;
        }
    }
    native_runtime_free(node->payload_address);
    native_runtime_free((unsigned)node);
    c->head=head;
    return 0;
}

RM_FN(native_mp3_FindIndex)
int native_mp3_FindIndex(mp3_node node,const char *path)
{
    if(!node || !path || !*path)return -1;
    unsigned i=0;
    do{
        if(!native_runtime_strcmp(node->payload_address,(unsigned)path))return (int)i;
        node=node->link8;
        ++i;
    }while(node);
    return -1;
}

RM_FN(native_mp3_FindNode)
mp3_node native_mp3_FindNode(mp3_node node,const char *path)
{
    if(!node || !path || !*path)return (mp3_node)-1;
    do{
        if(!native_runtime_strcmp(node->payload_address,(unsigned)path))return node;
        node=node->link8;
    }while(node);
    return (mp3_node)-1;
}

RM_FN(native_mp3_CopyPath)
int native_mp3_CopyPath(mp3_node node,unsigned index,char *out)
{
    if(!node)return -1;
    unsigned i=0;
    do{
        mp3_node next=node->link8;
        if(!next){
            if(i<index)return -1;
            unsigned path=node->payload_address;
            unsigned n=native_runtime_strlen(path);
            native_runtime_memcpy((unsigned)out,path,n);
            return 0;
        }
        node=next;
        ++i;
    }while(i<=index);
    node=node->link12;
    unsigned n=native_runtime_strlen(node->payload_address);
    native_runtime_memcpy((unsigned)out,node->payload_address,n);
    return 0;
}

RM_FN(native_mp3_PathStatus)
int native_mp3_PathStatus(const char *path)
{return native_fs_access(path,0) ? -1 : 0;}

RM_FN(native_mp3_ValidatePath)
int native_mp3_ValidatePath(const char *path)
{
    if((path[0]=='a'||path[0]=='A') && path[1]==':' && path[2]==92 && path[3])return 0;
    return -1;
}

RM_FN(native_mp3_BaseName)
int native_mp3_BaseName(const char *path,char *out)
{
    if(!path || !*path || !out)return -1;
    unsigned n=native_runtime_strlen((unsigned)path);
    while(n){
        --n;
        if(path[n]==92){
            native_runtime_strcpy((unsigned)out,(unsigned)path+n+1u);
            return 0;
        }
    }
    return -1;
}

RM_FN(native_mp3_CompareBytes)
int native_mp3_CompareBytes(const volatile unsigned char *a,const volatile unsigned char *b,int count)
{
    for(int i=0;i<count;++i){
        if(!a[i])return b[i] ? -1 : 0;
        if(!b[i])return a[i]!=0;
        unsigned l=a[i],r=b[i];
        if(l>r)return 1;
        l=a[i];
        r=b[i];
        if(l<r)return -1;
    }
    return 0;
}
