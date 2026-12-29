/* SPDX-License-Identifier: Apache-2.0
 * File and memory LRC readers 02089e4e/0208a28a..0208a8a8.
 * Count first, materialize on the second pass, then sort and pack.
 */
#include "native_boot_io.h"
#include "native_audio_ram.h"
#include "native_audio_lyric_load.h"
#include "native_runtime_integer.h"
#define AUDIO_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define INLINE static inline __attribute__((always_inline))
#define WORD(a) (*(volatile unsigned *)(a))
#define BYTE(a) (*(volatile unsigned char *)(a))
#define CHAR(a) (*(volatile signed char *)(a))
#define INPUT ((struct u_FAT_FILE *)WORD(NATIVE_AUDIO_RAM_LYRIC_INPUT))
#define BUFFER WORD(NATIVE_AUDIO_RAM_LYRIC_BUFFER)
#define POS WORD(NATIVE_AUDIO_RAM_LYRIC_POSITION)
#define END_POS WORD(NATIVE_AUDIO_RAM_LYRIC_END_POSITION)
#define LINE WORD(NATIVE_AUDIO_RAM_LYRIC_LINE)
#define TIMES WORD(NATIVE_AUDIO_RAM_LYRIC_TIMES)
#define TAGS WORD(NATIVE_AUDIO_RAM_LYRIC_TAGS)
#define TEXT WORD(NATIVE_AUDIO_RAM_LYRIC_TEXT)
#define BYTES WORD(NATIVE_AUDIO_RAM_LYRIC_BYTES)
#define COUNT WORD(NATIVE_AUDIO_RAM_LYRIC_COUNT)
#define CURRENT WORD(NATIVE_AUDIO_RAM_LYRIC_CURRENT)
#define ARTIST WORD(NATIVE_AUDIO_RAM_LYRIC_ARTIST)
#define TITLE WORD(NATIVE_AUDIO_RAM_LYRIC_TITLE)
#define ALBUM WORD(NATIVE_AUDIO_RAM_LYRIC_ALBUM)
#define AUTHOR WORD(NATIVE_AUDIO_RAM_LYRIC_AUTHOR)
#define OFFSET WORD(NATIVE_AUDIO_RAM_LYRIC_OFFSET)
#define MEMORY WORD(NATIVE_AUDIO_RAM_LYRIC_MEMORY)
#define CURSOR WORD(NATIVE_AUDIO_RAM_LYRIC_CURSOR)
#define START WORD(NATIVE_AUDIO_RAM_LYRIC_START)
#define LOADED WORD(BBK_IO_STORAGE_LYRIC_LOADED)
/* Read each field as a raw C33 word, including signed time bits and
 * pointer fields. Use the SDK layout for both temporary and joined tags. */
#define TAG(i) (TAGS+(i)*sizeof(native_audio_lyric_tag))
#define TAG_WORD(at,field) WORD((at)+offsetof(native_audio_lyric_tag,field))
_Static_assert(offsetof(native_audio_lyric_tag,Time)==0 &&
               offsetof(native_audio_lyric_tag,AllText)==8 &&
               offsetof(native_audio_lyric_tag,Offset)==12,"tag state layout");

AUDIO_FN(native_runtime_tolower)
int native_runtime_tolower(int c)
{
    int byte=(signed char)c;
    return (unsigned)byte-'A'<=25u ? byte+32 : byte;
}
AUDIO_FN(native_runtime_swap_bytes)
void native_runtime_swap_bytes(unsigned a,unsigned b,unsigned n)
{
    for (unsigned i=0;i<n;i++) {
        unsigned char left=BYTE(a+i);
        unsigned char right=BYTE(b+i);
        BYTE(a+i)=right;
        BYTE(b+i)=left;
    }
}

/* The stock partition moves the middle item to the front and sends
 * equal values to the left. Keep the original comparator order. */
AUDIO_FN(native_runtime_qsort)
void native_runtime_qsort(void *base,unsigned n,unsigned width,native_runtime_compare compare)
{
    if (n<2) return;
    unsigned first=(unsigned)base;
    unsigned low=first+width;
    if (n==2) {
        if (compare(base,(const void *)low)>0) native_runtime_swap_bytes(first,low,width);
        return;
    }
    native_runtime_swap_bytes(first,first+(n>>1)*width,width);
    unsigned high=first+(n-1)*width;
    unsigned left=0,right=0;
    while (low<=high) {
        if (compare(base,(const void *)low)<0) {
            native_runtime_swap_bytes(low,high,width);
            right++;
            high-=width;
        } else {
            left++;
            low+=width;
        }
    }
    native_runtime_swap_bytes(first,high,width);
    native_runtime_qsort(base,left,width,compare);
    native_runtime_qsort((void *)low,right,width,compare);
}

AUDIO_FN(native_audio_LyricCompare)
int native_audio_LyricCompare(const void *a,const void *b)
{
    unsigned left=TAG_WORD((unsigned)a,Time);
    return (int)(left-TAG_WORD((unsigned)b,Time));
}

AUDIO_FN(native_audio_SortLyrics)
void native_audio_SortLyrics(void)
{
    unsigned base=TAGS;
    native_runtime_qsort((void *)base,COUNT,sizeof(native_audio_lyric_tag),native_audio_LyricCompare);
}

AUDIO_FN(native_audio_JoinLyrics)
void native_audio_JoinLyrics(void)
{
    unsigned cursor=TEXT;
    for (unsigned i=0;(int)i<(int)COUNT;i++) {
        unsigned record=TAG(i);
        TAG_WORD(record,AllText)=TEXT;
        unsigned line=TAG_WORD(record,CurText);
        if (line) {
            (void)native_runtime_strcpy(cursor,line);
            line=TAG_WORD(TAG(i),CurText);
            if (line) {
                native_runtime_free(line);
                TAG_WORD(TAG(i),CurText)=0;
            }
        } else BYTE(cursor)=0;
        record=TAG(i);
        TAG_WORD(record,Offset)=cursor-TEXT;
        TAG_WORD(record,CurText)=cursor;
        cursor+=TAG_WORD(record,Length);
    }
}

AUDIO_FN(native_audio_LyricChar)
int native_audio_LyricChar(void)
{
    if (MEMORY) {
        unsigned pos=CURSOR;
        int value=CHAR(pos);
        if (!value) return -1;
        CURSOR=pos+1;
        return value;
    }
    unsigned pos=POS;
    if (pos==END_POS) {
        unsigned address=BUFFER;
        unsigned bytes=native_fs_fread((void *)address,1,512,INPUT);
        END_POS=bytes;
        POS=0;
        if (!bytes) return -1;
        pos=POS;
    }
    int value=CHAR(BUFFER+pos);
    POS=pos+1;
    return value;
}

AUDIO_FN(native_audio_LyricLine)
unsigned native_audio_LyricLine(unsigned out,unsigned capacity)
{
    unsigned used=0;
    while ((int)used<(int)(capacity-1)) {
        int c=(signed char)native_audio_LyricChar();
        if (c==-1) break;
        BYTE(out+used++)=(unsigned char)c;
        if (c=='\n') break;
    }
    BYTE(out+used)=0;
    return used;
}

AUDIO_FN(native_audio_LyricKey)
int native_audio_LyricKey(unsigned expected,unsigned label)
{
    unsigned n=native_runtime_strlen(label);
    for (unsigned i=0;(int)i<(int)n;i++)
        BYTE(label+i)=(unsigned char)native_runtime_tolower(CHAR(label+i));
    return native_runtime_strcmp(expected,label);
}

INLINE void metadata(unsigned p)
{
    unsigned colon=native_runtime_strchr(p,':');
    if (!colon) return;
    unsigned name_len=colon-p;
    unsigned start=colon+1;
    unsigned stop=native_runtime_strchr(start,']');
    if (!stop || stop==start) return;
    unsigned len=stop-start;
    unsigned name=native_runtime_malloc(name_len+1);
    /* The stock code tests the length register here, before allocating
     * the value. The key path has already required an ASCII letter. */
    if (!name_len) return;
    unsigned value=native_runtime_malloc(len+1);
    if (value) {
        (void)native_runtime_strncpy(name,p,name_len);
        BYTE(name+name_len)=0;
        (void)native_runtime_strncpy(value,start,len);
        BYTE(value+len)=0;
        if (!native_audio_LyricKey((unsigned)"ar",name)) ARTIST=value;
        else if (!native_audio_LyricKey((unsigned)"ti",name)) TITLE=value;
        else if (!native_audio_LyricKey((unsigned)"al",name)) ALBUM=value;
        else if (!native_audio_LyricKey((unsigned)"by",name)) AUTHOR=value;
        else {
            if (!native_audio_LyricKey((unsigned)"offset",name))
                OFFSET=(unsigned)native_gui_font_Atoi((const signed char *)value);
            native_runtime_free(value);
        }
    }
    if (name) native_runtime_free(name);
}

INLINE void continuation(unsigned count,unsigned measure)
{
    if (!count) return;
    unsigned length=native_runtime_strlen(LINE);
    if (measure) {
        BYTES+=length;
        return;
    }
    unsigned previous=count-1;
    length+=TAG_WORD(TAG(previous),Length);
    unsigned text=native_runtime_malloc(length+1);
    if (!text) return;
    (void)native_runtime_strcpy(text,TAG_WORD(TAG(previous),CurText));
    (void)native_runtime_strcat(text,LINE);
    unsigned at=TAG(previous);
    TAG_WORD(at,Length)=length;
    unsigned prior=TAG_WORD(at,CurText);
    if (prior) {
        native_runtime_free(prior);
        TAG_WORD(TAG(previous),CurText)=0;
    }
    TAG_WORD(TAG(previous),CurText)=text;
}

INLINE int digit(unsigned p)
{
    return native_format_digit_character((unsigned)CHAR(p));
}
INLINE unsigned number(unsigned *position)
{
    unsigned value=0,p=*position;
    while (digit(p)) {
        value=value*10u-48u+(unsigned)CHAR(p);
        p++;
    }
    *position=p;
    return value;
}

AUDIO_FN(native_audio_ParseLyrics)
unsigned native_audio_ParseLyrics(unsigned measure)
{
    unsigned count=0;
    POS=0;
    END_POS=0;
    if (MEMORY) CURSOR=START;
    else (void)native_fs_fseek(INPUT,0,0);
    while (native_audio_LyricLine(LINE,1024)) {
        unsigned open=native_runtime_strchr(LINE,'[');
        unsigned scan=LINE;
        while (scan!=open) {
            int c=CHAR(scan);
            if (c!=' ' && c!='\t') break;
            scan++;
        }
        if (!open || scan!=open) {
            continuation(count,measure);
            continue;
        }
        unsigned p=open+1,marks=0;
        for (;;) {
            if (!digit(p)) {
                if (native_runtime_isalpha((unsigned)CHAR(p)) && !measure) metadata(p);
                goto next_line;
            }
            unsigned minutes=number(&p);
            if (CHAR(p++)!=':' || !digit(p)) goto next_line;
            unsigned seconds=number(&p);
            unsigned fraction=0;
            if (CHAR(p)=='.') {
                p++;
                if (!digit(p)) goto next_line;
                unsigned multiplier=100;
                while (digit(p)) {
                    fraction+=((unsigned)CHAR(p)-48u)*multiplier;
                    multiplier=native_runtime_map_divide(multiplier,10);
                    p++;
                }
            }
            if (CHAR(p)!=']') goto next_line;
            if (marks<204) {
                WORD(TIMES+(marks<<2))=(minutes*60u+seconds)*1000u+fraction;
                marks++;
            }
            p++;
            if (CHAR(p)!='[') break;
            p++;
        }
        unsigned len=native_runtime_strlen(p);
        if (!len) continue;
        if (measure) {
            count+=marks;
            BYTES+=len*marks;
        } else {
            for (unsigned i=0;i<marks;i++) {
                unsigned text=native_runtime_malloc(len+1);
                if (text) (void)native_runtime_strcpy(text,p);
                unsigned tag=TAG(count);
                unsigned time=WORD(TIMES+(i<<2));
                TAG_WORD(tag,Time)=time-OFFSET;
                TAG_WORD(tag,CurText)=text;
                TAG_WORD(tag,Length)=len;
                count++;
            }
        }
next_line:
        continue;
    }
    return count;
}

INLINE void release(unsigned address)
{
    unsigned value=WORD(address);
    if (value) {
        native_runtime_free(value);
        WORD(address)=0;
    }
}

AUDIO_FN(native_audio_LoadLyrics)
unsigned native_audio_LoadLyrics(unsigned source,unsigned memory)
{
    BYTES=0;
    if (LOADED) return 0;
    MEMORY=memory;
    if (memory) {
        START=source;
        CURSOR=source;
        BUFFER=0;
    } else {
        struct u_FAT_FILE *file=native_fs_fopen((const char *)source,"rb");
        WORD(NATIVE_AUDIO_RAM_LYRIC_INPUT)=(unsigned)file;
        if (!file) return 0;
        unsigned input=native_runtime_malloc(512);
        BUFFER=input;
        if (!input) {
            (void)native_fs_fclose(INPUT);
            return 0;
        }
    }
    unsigned line=native_runtime_malloc(1024);
    LINE=line;
    if (!line) {
        if (!memory) (void)native_fs_fclose(INPUT);
        release(NATIVE_AUDIO_RAM_LYRIC_BUFFER);
        return 0;
    }
    unsigned times=native_runtime_malloc(816);
    TIMES=times;
    if (!times) {
        if (!memory) (void)native_fs_fclose(INPUT);
        release(NATIVE_AUDIO_RAM_LYRIC_BUFFER);
        release(NATIVE_AUDIO_RAM_LYRIC_LINE);
        return 0;
    }
    ARTIST=0;
    TITLE=0;
    ALBUM=0;
    AUTHOR=0;
    OFFSET=0;
    CURRENT=0;
    COUNT=native_audio_ParseLyrics(1);
    int accepted=0;
    if (BYTES) {
        unsigned text=native_runtime_malloc(BYTES+1);
        TEXT=text;
        if (text) {
            accepted=1;
            unsigned n=COUNT;
            if (n) {
                unsigned table=native_runtime_malloc(n*sizeof(native_audio_lyric_tag));
                TAGS=table;
                if (table) {
                    (void)native_audio_ParseLyrics(0);
                    native_audio_SortLyrics();
                    native_audio_JoinLyrics();
                    LOADED=1;
                } else COUNT=0;
            }
        }
    }
    if (!memory) (void)native_fs_fclose(INPUT);
    release(NATIVE_AUDIO_RAM_LYRIC_BUFFER);
    release(NATIVE_AUDIO_RAM_LYRIC_LINE);
    release(NATIVE_AUDIO_RAM_LYRIC_TIMES);
    return accepted ? COUNT : 0;
}
