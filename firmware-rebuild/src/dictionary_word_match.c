/* SPDX-License-Identifier: Apache-2.0
 * 0204646e, 020465f4 and 02046c32. Index entries are big-endian 24-bit offsets.
 * Comparison is bytewise for double-byte queries. Latin queries also skip
 * punctuation, fold case and use the dictionary's legacy accent table.
 */
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_decoder_ram.h"
#include "native_dictionary_source_ram.h"
#include "native_dictionary_reader_state.h"
#include "native_dictionary_query_text.h"
#include "native_dictionary_apps.h"
#define W(a) DICT_WORD(a)
#define B(a) DICT_BYTE(a)
#define H(a) (*(volatile unsigned short *)(unsigned)(a))

static int compare_word(unsigned buffer,unsigned length,int latin)
{
    DICT_LOOKUP.current=buffer;
    DICT_LOOKUP.position=0;
    if(!length)return 0;
    do{
        unsigned actual;
        if(latin){
            unsigned p=DICT_LOOKUP.current;
            while((unsigned char)(B(p)-33u)<=14u && B(p)!=','){
                ++p;
                DICT_LOOKUP.current=p;
            }
            actual=B(DICT_LOOKUP.current);
            if(actual-'a'>25u){
                if(actual-'A'<=25u)actual+=32;
                else{
                    p=DICT_LOOKUP.current;
                    if(B(p)==0xa8 && B(p+1)>0xa3){
                        DICT_LOOKUP.current=p+1;
                        unsigned offset=B(p+1)-0xa4u;
                        B(p+1)=B(BBK_DICT_CONFIG_ROM(word_fill)+offset);
                        actual=B(DICT_LOOKUP.current);
                    }else{
                        if(B(p)-'0'<=9u){
                            unsigned next=B(p+1);
                            if(!next || next==',')return 1;
                        }
                        unsigned term=B(DICT_LOOKUP.current);
                        if(!term || term==',')return 1;
                    }
                }
            }
        }else actual=B(DICT_LOOKUP.current);
        unsigned offset=DICT_LOOKUP.position;
        unsigned wanted=B(DICT_QUERY_ADDRESS+offset);
        if(latin && wanted-'A'<=25u)wanted+=32;
        if(wanted!=actual)return wanted>actual ? 1 : -1;
        DICT_LOOKUP.current=DICT_LOOKUP.current+1;
        unsigned char next=(unsigned char)(DICT_LOOKUP.position+1u);
        DICT_LOOKUP.position=next;
        if(next>=length)break;
    }while(1);
    return 0;
}

DICT_FN(native_dictionary_SearchInterval)
int native_dictionary_SearchInterval(const char *query)
{
    unsigned char word[100];
    unsigned match=~0u;
    DICT_QUERY_ADDRESS=(unsigned)query;
    int latin=B((unsigned)query)<=0x80;
    unsigned length=(unsigned short)native_runtime_strlen(DICT_QUERY_ADDRESS);
    DICT_READER.output_address=(unsigned)word;
    DICT_READER.last_delta=0;
    for(;;){
        unsigned first=DICT_RANGE.first;
        unsigned limit=DICT_RANGE.limit;
        if(first>=limit)break;
        unsigned middle=(first+limit)>>1;
        DICT_READER.first_in_block=(unsigned short)(middle&15u);
        DICT_READER.block_number=(unsigned)((int)middle>>4);
        if(!(unsigned short)native_dictionary_ConsumeText())break;
        int comparison=compare_word((unsigned)word,length,latin);
        if(comparison>0){
            DICT_RANGE.first=middle+1u;
        }else{
            if(!comparison){
                match=middle;
                unsigned end=DICT_RANGE.limit;
                if((int)(end-DICT_RANGE.first)<=1)break;
            }
            DICT_RANGE.limit=middle;
        }
    }
    return (int)match;
}

typedef union { unsigned word[2]; unsigned char bytes[8]; } packed_offset;
static unsigned read_offset(volatile packed_offset *raw,unsigned position)
{
    native_runtime_memcpy((unsigned)raw,position,3);
    unsigned char last=raw->bytes[2];
    unsigned char first=raw->bytes[0];
    raw->bytes[2]=first;
    raw->bytes[0]=last;
    return raw->word[0];
}

int native_dictionary_SearchBufferedInterval(const char *);
static int indexed_search(const char *query,int sequential)
{
    volatile packed_offset raw;
    native_runtime_memset((unsigned)&raw,0,5);
    unsigned position=DICT_INPUT.index_offset;
    if(!position){
        DICT_RANGE.first=0;
        DICT_RANGE.limit=DICT_READER.entry_count.word;
        return sequential==2 ? native_dictionary_SearchBufferedInterval(query) : native_dictionary_SearchInterval(query);
    }
    if(!DICT_SOURCE_RAM.index_read){
        if(sequential){
            if(native_fs_fseek((struct u_FAT_FILE *)DICT_SOURCE_RAM.file,(long)position,0)==-1 && sequential==1)
                native_dictionary_ErrorMessage((const char *)BBK_DICT_CONFIG_ROM(bad_word_position));
            native_fs_fread((void *)DICT_INDEX_BASE,1,BBK_DICT_PACKED_INDEX_SIZE,(struct u_FAT_FILE *)DICT_SOURCE_RAM.file);
        }else native_fs_abs_read((void *)DICT_INDEX_BASE,position,BBK_DICT_PACKED_INDEX_SIZE,(struct u_FAT_FILE *)DICT_SOURCE_RAM.file);
        DICT_SOURCE_RAM.index_read=1;
    }
    unsigned p=(unsigned)query;
    unsigned lead=B(p);
    int slot;
    int first_letter=0;
    if(lead>0x80){
        unsigned n=0;
        unsigned boundary=B(BBK_DICT_CONFIG_ROM(word_boundaries));
        if(boundary<=B(p+1)){
            ++n;
            while(n<=5){
                boundary=B(BBK_DICT_CONFIG_ROM(word_boundaries)+n);
                if(boundary>B(p+1))break;
                ++n;
            }
        }
        slot=(short)((B(p)-0x81u)*6u+n-1u);
    }else{
        int first=(short)(lead>96 ? lead-97u : B(p)-65u);
        unsigned second=B(p+1);
        if(second==' ' || !second){
            first_letter=first==0;
            slot=first_letter ? 0 : (short)(26*first-1);
        }else{
            second=B(p+1);
            int next=second>96 ? (int)second-97 : (int)B(p+1)-65;
            slot=(short)(26*first+next);
        }
    }
    unsigned offset=DICT_INDEX_BASE+3u*(unsigned)slot;
    if(first_letter)DICT_RANGE.first=0;
    else{
        unsigned start=read_offset(&raw,offset);
        DICT_RANGE.first=start;
        if(start)DICT_RANGE.first=start-1u;
    }
    unsigned stop=read_offset(&raw,offset+3)+1;
    DICT_RANGE.limit=stop;
    unsigned count=DICT_READER.entry_count.word;
    if(stop>count)DICT_RANGE.limit=count;
    return sequential==2 ? native_dictionary_SearchBufferedInterval(query) : native_dictionary_SearchInterval(query);
}

DICT_FN(native_dictionary_SearchWord)
int native_dictionary_SearchWord(const char *query)
{
    return indexed_search(query,0);
}

/* 020465f4 explicitly changes the file position to read the index and
 * fetches the first matching row, unlike the single-word lookup. */
DICT_FN(native_dictionary_FindFirstText)
int native_dictionary_FindFirstText(const char *query,unsigned char *out)
{
    int row=indexed_search(query,1);
    if(row!=-1){
        DICT_READER.output_address=(unsigned)out;
        DICT_READER.block_number=(unsigned)(row>>4);
        DICT_READER.first_in_block=(unsigned short)(row%16);
        DICT_READER.last_delta=0;
        native_dictionary_ConsumeText();
    }
    return row;
}

/* 0204715e..020477d6. A buffered source has a separate decoder front
 * end. Its globals are part of the original cursor and search state. */

DICT_FN(native_dictionary_ConsumeBufferedText)
unsigned native_dictionary_ConsumeBufferedText(void)
{
    volatile packed_offset raw;
    native_runtime_memset((unsigned)&raw,0,5);
    DICT_SOURCE_RAM.bits_left.word=0;
    DICT_SOURCE_RAM.current_byte=0;
    DICT_SOURCE_RAM.written=0;
    DICT_RANGE.row=0;
    DICT_INPUT.next_byte=0;
    DICT_RANGE.history_size=BBK_DICT_HISTORY_SIZE;
    DICT_READER.block_offset=0;
    unsigned offset=3u*DICT_READER.block_number;
    DICT_READER.index_position=offset;
    unsigned base=DICT_LOOKUP.cached_data;
    unsigned p=base+offset;
    raw.bytes[0]=B(p+2);
    raw.bytes[1]=B(p+1);
    raw.bytes[2]=B(p);
    unsigned displacement=raw.word[0];
    DICT_READER.block_offset=displacement;
    unsigned start=DICT_READER.text_start;
    start-=DICT_READER.index_start;
    start+=displacement;
    DICT_READER.read_position=start;
    unsigned remain=DICT_READER.file_end-start;
    if(remain>0x1000)remain=0x1000;
    else{
        base=DICT_LOOKUP.cached_data;
        start=DICT_READER.read_position;
        remain=DICT_READER.file_end-start;
    }
    native_runtime_memcpy(DICT_TEXT_BASE,base+start,remain);
    native_dictionary_ExpandText();
    return DICT_SOURCE_RAM.written;
}

DICT_FN(native_dictionary_ReadBufferedText)
int native_dictionary_ReadBufferedText(int row,unsigned char *output,int raw_capacity,int raw_count)
{
    int count=(short)raw_count;
    if(row<0 || count<0)return 0;
    if(row>(int)DICT_READER.entry_count.word)return -1;
    DICT_READER.output_address=(unsigned)output;
    unsigned end=(unsigned)row+(unsigned)count;
    if((int)end>(int)DICT_READER.entry_count.word){
        count=(short)((unsigned)count-(end-DICT_READER.entry_count.low));
        if(!count)return -1;
    }
    DICT_READER.block_number=(unsigned)(row>>4);
    DICT_READER.first_in_block=(unsigned short)(row%16);
    DICT_READER.last_delta=(unsigned short)(count-1);
    native_dictionary_ConsumeBufferedText();
    if((int)DICT_SOURCE_RAM.written>(short)raw_capacity)
        native_dictionary_ErrorMessage((const char *)BBK_DICT_CONFIG_ROM(too_small));
    return count;
}

static void strip_annotations(unsigned char *word)
{
    unsigned p=DICT_WORD_BASE,n=0;
    while(B(p)){
        if(B(p)=='('){
            ++p;
            while(B(p)!=')' && B(p))++p;
            if(B(p)==')')++p;
        }else word[n++]=B(p++);
    }
    word[n]=0;
    DICT_LOOKUP.current=(unsigned)word;
}

static void compare_buffered(void)
{
    DICT_LOOKUP.order=0;
    DICT_LOOKUP.position=0;
    if(!DICT_LOOKUP.length)return;
    do{
        if(DICT_LOOKUP.latin){
            unsigned p=DICT_LOOKUP.current;
            while((unsigned char)(B(p)-33u)<=14u && B(p)!=',')DICT_LOOKUP.current=++p;
            unsigned actual=B(DICT_LOOKUP.current);
            DICT_LOOKUP.actual=actual;
            if(actual-'a'>25u){
                if(actual-'A'<=25u)DICT_LOOKUP.actual=actual+32;
                else{
                    p=DICT_LOOKUP.current;
                    if(B(p)==0xa8 && B(p+1)>0xa3){
                        DICT_LOOKUP.current=p+1;
                        B(p+1)=B(BBK_DICT_CONFIG_ROM(word_fill)+(B(p+1)-0xa4u));
                        DICT_LOOKUP.actual=B(DICT_LOOKUP.current);
                    }else{
                        if(B(p)-'0'<=9u){
                            unsigned next=B(p+1);
                            if(!next || next==',')goto earlier;
                        }
                        unsigned end=B(DICT_LOOKUP.current);
                        if(end==',' || !end)goto earlier;
                    }
                }
            }
            unsigned pos=DICT_LOOKUP.position;
            unsigned key=B(DICT_QUERY_ADDRESS+pos);
            DICT_LOOKUP.wanted=key;
            if(key-'A'<=25u)DICT_LOOKUP.wanted=key+32;
        }else{
            DICT_LOOKUP.actual=B(DICT_LOOKUP.current);
            unsigned pos=DICT_LOOKUP.position;
            DICT_LOOKUP.wanted=B(DICT_QUERY_ADDRESS+pos);
        }
        unsigned key=DICT_LOOKUP.wanted;
        unsigned value=DICT_LOOKUP.actual;
        if(key!=value){
            if(key>value)goto earlier;
            DICT_LOOKUP.order=1;
            return;
        }
        DICT_LOOKUP.current=DICT_LOOKUP.current+1;
        unsigned char next=(unsigned char)(DICT_LOOKUP.position+1u);
        DICT_LOOKUP.position=next;
        if(next>=DICT_LOOKUP.length)return;
    }while(1);
earlier:
    DICT_LOOKUP.order=0xffff;
}

DICT_FN(native_dictionary_SearchBufferedInterval)
int native_dictionary_SearchBufferedInterval(const char *query)
{
    unsigned char stripped[100];
    native_runtime_memset((unsigned)stripped,0,100);
    DICT_LOOKUP.found=0;
    DICT_LOOKUP.middle=~0u;
    DICT_LOOKUP.match=~0u;
    DICT_QUERY_ADDRESS=(unsigned)query;
    DICT_LOOKUP.length=0;
    DICT_LOOKUP.latin=1;
    if(B((unsigned)query)>0x80)DICT_LOOKUP.latin=0;
    DICT_LOOKUP.length=(unsigned short)native_runtime_strlen(DICT_QUERY_ADDRESS);
    DICT_READER.output_address=DICT_WORD_BASE;
    DICT_READER.last_delta=0;
    for(;;){
        unsigned first=DICT_RANGE.first;
        unsigned limit=DICT_RANGE.limit;
        if(first>=limit)break;
        unsigned middle=(first+limit)>>1;
        DICT_LOOKUP.middle=middle;
        DICT_READER.first_in_block=middle&15u;
        DICT_READER.block_number=(unsigned)((int)DICT_LOOKUP.middle>>4);
        if(!(unsigned short)native_dictionary_ConsumeBufferedText())break;
        DICT_LOOKUP.current=DICT_WORD_BASE;
        if(DICT_KIND==9)strip_annotations(stripped);
        compare_buffered();
        int order=(short)DICT_LOOKUP.order;
        if(order<0){
            unsigned next=DICT_LOOKUP.middle+1;
            DICT_LOOKUP.middle=next;
            DICT_RANGE.first=next;
        }else if(order>0)DICT_RANGE.limit=DICT_LOOKUP.middle;
        else{
            DICT_LOOKUP.found=1;
            unsigned row=DICT_LOOKUP.middle;
            DICT_LOOKUP.match=row;
            unsigned span=DICT_RANGE.limit;
            span-=DICT_RANGE.first;
            DICT_LOOKUP.span=span;
            if((int)span<=1)break;
            DICT_RANGE.limit=row;
        }
    }
    return DICT_LOOKUP.found ? (int)DICT_LOOKUP.match : -1;
}

DICT_FN(native_dictionary_SearchBufferedWord)
int native_dictionary_SearchBufferedWord(const char *query)
{
    return indexed_search(query,2);
}
