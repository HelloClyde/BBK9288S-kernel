/* SPDX-License-Identifier: Apache-2.0
 * Factory search result wildcards, 0204f02c..0204f6ae.
 * Forward pages stream directly. Reverse pages use the scratch area and
 * reverse both the NUL-separated text and the parallel row numbers.
 */
#include "native_dictionary_view_ram.h"
#include "native_dictionary_query_controllers.h"
#include "native_dictionary_query_text.h"
#include "native_dictionary_viewer.h"
#define W(a) DICT_WORD(a)
#define B(a) DICT_BYTE(a)
int native_dictionary_ReadBufferedText(int,unsigned char *,int,int);
int native_dictionary_SearchBufferedWord(const char *);
int native_dictionary_SearchWord(const char *);

DICT_FN(native_dictionary_ReadCurrentText)
int native_dictionary_ReadCurrentText(int row,unsigned char *output,int capacity,int count)
{
    if(B(BBK_DICT_ROWS_ADDR(buffered)))return (short)native_dictionary_ReadBufferedText(row,output,(short)capacity,(short)count);
    return (short)native_dictionary_ReadText(row,output,(short)capacity,(short)count);
}

static int lookup(const char *query,int buffered)
{
    return buffered ? native_dictionary_SearchBufferedWord(query) : native_dictionary_SearchWord(query);
}

DICT_FN(native_dictionary_FindCurrentWord)
int native_dictionary_FindCurrentWord(const char *query)
{
    if(!B((unsigned)query))return 0;
    return lookup(query,B(BBK_DICT_ROWS_ADDR(buffered)));
}

static int ignored(unsigned c)
{
    return c=='.' || c=='-' || c=='=' || c=='#' || c=='*' || c==',' ||
           c=='&' || c=='\'' || c-'0'<=9u;
}

DICT_FN(native_dictionary_WildcardMatch)
unsigned native_dictionary_WildcardMatch(const char *pattern,const char *item)
{
    unsigned char history[60];
    unsigned char key=0,at=255,depth=0;
    unsigned q=(unsigned)pattern,p=(unsigned)item;
    history[0]=key;
    history[1]=at;
    for(;;){
        if(B(q+key)=='*'){
            do{++key;}while(B(q+key)=='*');
            history[depth]=key;
            history[depth+1]=at;
            depth+=2;
            continue;
        }
        do{++at;}while(ignored(B(p+at)));
        unsigned expected=B(q+key),value=B(p+at);
        int same;
        if(expected=='?')same=value!=0;
        else{
            if(expected-'A'<=25u)expected+=32;
            if(value-'A'<=25u)value+=32;
            else{
                if(B(p+at)-'1'<=8u && !B(p+at+1))++at;
                value=B(p+at);
            }
            same=expected==value;
        }
        if(same){
            ++key;
            if(!B(q+key-1u))return 1;
            continue;
        }
        if(!depth)return 0;
        depth-=2;
        key=history[depth];
        at=(unsigned char)(history[depth+1]+1u);
        if(!B(p+at))return 0;
        history[depth]=key;
        history[depth+1]=at;
        depth+=2;
    }
}

static int next_letter(const char *query,char *key,int limit)
{
    unsigned c=B((unsigned)query);
    if(c=='z' || c=='Z')return limit;
    key[0]=(char)(B((unsigned)query)+1u);
    key[1]=0;
    int buffered=B(BBK_DICT_ROWS_ADDR(buffered));
    int row=lookup(key,buffered);
    while(row==-1 && (unsigned char)key[0]-'a'<=25u){
        ++key[0];
        row=lookup(key,buffered);
    }
    while(row==-1 && (unsigned char)key[0]-'A'<=25u){
        ++key[0];
        row=lookup(key,buffered);
    }
    return row==-1 ? limit : row;
}

static unsigned after(unsigned p)
{
    return p+(unsigned char)native_runtime_strlen(p)+1u;
}

static unsigned save(unsigned dest,unsigned source,unsigned rows,unsigned row)
{
    unsigned size=(unsigned char)native_runtime_strlen(source);
    native_runtime_memcpy(dest,source,size);
    W(rows)=row;
    B(dest+size)=0;
    return dest+size+1u;
}

/* The scan and the final copy have distinct backwards walks in the ROM. */
static unsigned previous_match(unsigned start,unsigned word)
{
    unsigned p=word-2;
    while(B(p)){
        if(p==start)return start;
        --p;
    }
    return p+1;
}

static unsigned previous_copy(unsigned start,unsigned word)
{
    unsigned p=word-2;
    while(B(p)){
        --p;
        if(p==start)return start;
    }
    return p+1;
}

DICT_FN(native_dictionary_CollectWildcardRows)
unsigned native_dictionary_CollectWildcardRows(const char *query,unsigned output,
    unsigned char wanted,int initial,unsigned rows,unsigned char forward,int limit)
{
    char key[4];
    native_runtime_memset((unsigned)key,0,3);
    unsigned scratch=native_runtime_malloc(0x5000);
    native_runtime_memset(scratch,0,0x5000);
    if(scratch)native_runtime_memset(scratch,0,0x5000);
    unsigned reverse=native_runtime_malloc(0x1000);
    native_runtime_memset(reverse,0,0x1000);
    if(reverse)native_runtime_memset(reverse,0,0x1000);
    unsigned char count=0;
    unsigned start=(unsigned)initial;
    if(!forward){
        unsigned dest=reverse,index=reverse+1000;
        int low=0;
        unsigned first=B((unsigned)query);
        if(first!='A' && first!='a'){
            key[0]=(char)B((unsigned)query);
            key[1]=0;
            low=lookup(key,B(BBK_DICT_ROWS_ADDR(buffered)));
        }
        for(;;){
            unsigned n;
            if((int)(start-100u)>=low){
                n=100;
                start-=100u;
            }else if((int)start>low){
                n=(unsigned char)(start-(unsigned)low);
                start=(unsigned)low;
            }else{
                if(wanted==9 && count<wanted){
                    count=0;
                    start=(unsigned)low;
                    forward=1;
                }
                break;
            }
            if(!n)break;
            native_runtime_memset(scratch,0,0x5000);
            native_dictionary_ReadCurrentText((int)start,(unsigned char *)scratch,0x1800,n);
            unsigned word=scratch;
            for(unsigned i=1;i<n;++i)word=after(word);
            for(unsigned i=n;i;--i){
                if((unsigned char)native_dictionary_WildcardMatch(query,(const char *)word)){
                    dest=save(dest,word,index,start+i-1u);
                    index+=4;
                    if(++count==wanted)break;
                }
                word=previous_match(scratch,word);
            }
            if(count>=wanted){count=wanted;break;}
        }
    }
    if(forward){
        unsigned dest=output,index=rows;
        int high=next_letter(query,key,limit);
        for(;;){
            unsigned n=(int)(start+100u)<=high ? 100u : (unsigned char)((unsigned)high-start);
            if(!n)break;
            /* The original memset at 0204f39e passes zero as the length. */
            native_runtime_memset(scratch,0x5000,0);
            native_dictionary_ReadCurrentText((int)start,(unsigned char *)scratch,0x5000,n);
            unsigned word=scratch;
            for(unsigned i=0;i<n;++i){
                if((unsigned char)native_dictionary_WildcardMatch(query,(const char *)word)){
                    dest=save(dest,word,index,start+i);
                    index+=4;
                    ++count;
                }
                if(count>=wanted){count=wanted;break;}
                word=after(word);
            }
            if(count>=wanted)break;
            start+=n;
        }
    }else if(count){
        unsigned base=reverse;
        unsigned index=reverse+996+4u*count;
        for(unsigned i=1;i<count;++i)reverse=after(reverse);
        for(unsigned i=count;i;--i){
            native_runtime_strcpy(output,reverse);
            unsigned size=(unsigned char)native_runtime_strlen(reverse);
            B(output+size)=0;
            W(rows)=W(index);
            rows+=4;index-=4;
            if(i>1){
                output+=size+1u;
                reverse=previous_copy(base,reverse);
            }
        }
    }
    native_runtime_free(scratch);
    native_runtime_free(reverse);
    return count;
}
