/* SPDX-License-Identifier: Apache-2.0
 * File and memory LRC readers 02089e4e/0208a28a..0208a8a8.
 * Count first, materialize on the second pass, then sort and pack.
 */
#include "native_boot_io.h"
#include "native_audio_lyric_records.h"
#include "native_audio_lyric_load.h"
#include "native_runtime_integer.h"
#define AUDIO_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define INLINE static inline __attribute__((always_inline))
#define WORD(a) (*(volatile unsigned *)(a))
#define BYTE(a) (*(volatile unsigned char *)(a))
#define CHAR(a) (*(volatile signed char *)(a))
#define INPUT ((struct u_FAT_FILE *)AUDIO_LRC.input)
#define LOADED WORD(BBK_IO_STORAGE_LYRIC_LOADED)
/* Keep unsigned address arithmetic and a single volatile transfer per
 * field. In particular CurText and AllText are pointers, not unsigned
 * aliases. Each TAG reads the current table again after runtime calls. */
#define TAG_FIELD(address,member) (*(volatile __typeof__(((native_audio_lyric_tag *)0)->member) *) \
    ((native_audio_address32)(address)+offsetof(native_audio_lyric_tag,member)))
#define MARK(i) WORD(AUDIO_LRC.times+(i)*sizeof(unsigned))
#define TAG(i) native_lyric_record_address(AUDIO_LRC.tags,(i))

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
    unsigned left=(unsigned)TAG_FIELD(a,Time);
    return (int)(left-(unsigned)TAG_FIELD(b,Time));
}

AUDIO_FN(native_audio_SortLyrics)
void native_audio_SortLyrics(void)
{
    unsigned base=AUDIO_LRC.tags;
    native_runtime_qsort((void *)base,AUDIO_LRC.count,sizeof(native_audio_lyric_tag),native_audio_LyricCompare);
}

AUDIO_FN(native_audio_JoinLyrics)
void native_audio_JoinLyrics(void)
{
    unsigned cursor=AUDIO_LRC.text;
    for (unsigned i=0;(int)i<(int)AUDIO_LRC.count;i++) {
        unsigned record=TAG(i);
        TAG_FIELD(record,AllText)=(const char *)AUDIO_LRC.text;
        unsigned line=(unsigned)TAG_FIELD(record,CurText);
        if (line) {
            (void)native_runtime_strcpy(cursor,line);
            line=(unsigned)TAG_FIELD(TAG(i),CurText);
            if (line) {
                native_runtime_free(line);
                TAG_FIELD(TAG(i),CurText)=0;
            }
        } else BYTE(cursor)=0;
        record=TAG(i);
        TAG_FIELD(record,Offset)=(long)(cursor-AUDIO_LRC.text);
        TAG_FIELD(record,CurText)=(const char *)cursor;
        cursor+=(unsigned)TAG_FIELD(record,Length);
    }
}

AUDIO_FN(native_audio_LyricChar)
int native_audio_LyricChar(void)
{
    if (AUDIO_LRC.memory) {
        unsigned pos=AUDIO_LRC.cursor;
        int value=CHAR(pos);
        if (!value) return -1;
        AUDIO_LRC.cursor=pos+1;
        return value;
    }
    unsigned pos=AUDIO_LRC.position;
    if (pos==AUDIO_LRC.end_position) {
        unsigned address=AUDIO_LRC.buffer;
        unsigned bytes=native_fs_fread((void *)address,1,LRC_REFILL_BYTES,INPUT);
        AUDIO_LRC.end_position=bytes;
        AUDIO_LRC.position=0;
        if (!bytes) return -1;
        pos=AUDIO_LRC.position;
    }
    int value=CHAR(AUDIO_LRC.buffer+pos);
    AUDIO_LRC.position=pos+1;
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
        if (!native_audio_LyricKey((unsigned)"ar",name)) AUDIO_LRC.artist=value;
        else if (!native_audio_LyricKey((unsigned)"ti",name)) AUDIO_LRC.title=value;
        else if (!native_audio_LyricKey((unsigned)"al",name)) AUDIO_LRC.album=value;
        else if (!native_audio_LyricKey((unsigned)"by",name)) AUDIO_LRC.author=value;
        else {
            if (!native_audio_LyricKey((unsigned)"offset",name))
                AUDIO_LRC.offset=(unsigned)native_gui_font_Atoi((const signed char *)value);
            native_runtime_free(value);
        }
    }
    if (name) native_runtime_free(name);
}

INLINE void continuation(unsigned count,unsigned measure)
{
    if (!count) return;
    unsigned length=native_runtime_strlen(AUDIO_LRC.line);
    if (measure) {
        AUDIO_LRC.bytes+=length;
        return;
    }
    unsigned previous=count-1;
    length+=(unsigned)TAG_FIELD(TAG(previous),Length);
    unsigned text=native_runtime_malloc(length+1);
    if (!text) return;
    (void)native_runtime_strcpy(text,(unsigned)TAG_FIELD(TAG(previous),CurText));
    (void)native_runtime_strcat(text,AUDIO_LRC.line);
    unsigned at=TAG(previous);
    TAG_FIELD(at,Length)=(long)length;
    unsigned prior=(unsigned)TAG_FIELD(at,CurText);
    if (prior) {
        native_runtime_free(prior);
        TAG_FIELD(TAG(previous),CurText)=0;
    }
    TAG_FIELD(TAG(previous),CurText)=(const char *)text;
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
    AUDIO_LRC.position=0;
    AUDIO_LRC.end_position=0;
    if (AUDIO_LRC.memory) AUDIO_LRC.cursor=AUDIO_LRC.start;
    else (void)native_fs_fseek(INPUT,0,0);
    while (native_audio_LyricLine(AUDIO_LRC.line,LRC_LINE_BYTES)) {
        unsigned open=native_runtime_strchr(AUDIO_LRC.line,'[');
        unsigned scan=AUDIO_LRC.line;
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
            if (marks<LRC_MARKS_PER_LINE) {
                MARK(marks)=(minutes*60u+seconds)*1000u+fraction;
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
            AUDIO_LRC.bytes+=len*marks;
        } else {
            for (unsigned i=0;i<marks;i++) {
                unsigned text=native_runtime_malloc(len+1);
                if (text) (void)native_runtime_strcpy(text,p);
                unsigned tag=TAG(count);
                unsigned time=MARK(i);
                TAG_FIELD(tag,Time)=(long)(time-AUDIO_LRC.offset);
                TAG_FIELD(tag,CurText)=(const char *)text;
                TAG_FIELD(tag,Length)=(long)len;
                count++;
            }
        }
next_line:
        continue;
    }
    return count;
}

INLINE void release(volatile native_audio_address32 *field)
{
    unsigned value=*field;
    if (value) {
        native_runtime_free(value);
        *field=0;
    }
}

AUDIO_FN(native_audio_LoadLyrics)
unsigned native_audio_LoadLyrics(unsigned source,unsigned memory)
{
    AUDIO_LRC.bytes=0;
    if (LOADED) return 0;
    AUDIO_LRC.memory=memory;
    if (memory) {
        AUDIO_LRC.start=source;
        AUDIO_LRC.cursor=source;
        AUDIO_LRC.buffer=0;
    } else {
        struct u_FAT_FILE *file=native_fs_fopen((const char *)source,"rb");
        AUDIO_LRC.input=(unsigned)file;
        if (!file) return 0;
        unsigned input=native_runtime_malloc(LRC_REFILL_BYTES);
        AUDIO_LRC.buffer=input;
        if (!input) {
            (void)native_fs_fclose(INPUT);
            return 0;
        }
    }
    unsigned line=native_runtime_malloc(LRC_LINE_BYTES);
    AUDIO_LRC.line=line;
    if (!line) {
        if (!memory) (void)native_fs_fclose(INPUT);
        release(&AUDIO_LRC.buffer);
        return 0;
    }
    unsigned times=native_runtime_malloc(sizeof(native_audio_lyric_marks));
    AUDIO_LRC.times=times;
    if (!times) {
        if (!memory) (void)native_fs_fclose(INPUT);
        release(&AUDIO_LRC.buffer);
        release(&AUDIO_LRC.line);
        return 0;
    }
    AUDIO_LRC.artist=0;
    AUDIO_LRC.title=0;
    AUDIO_LRC.album=0;
    AUDIO_LRC.author=0;
    AUDIO_LRC.offset=0;
    AUDIO_LRC.current=0;
    AUDIO_LRC.count=native_audio_ParseLyrics(1);
    int accepted=0;
    if (AUDIO_LRC.bytes) {
        unsigned text=native_runtime_malloc(AUDIO_LRC.bytes+1);
        AUDIO_LRC.text=text;
        if (text) {
            accepted=1;
            unsigned n=AUDIO_LRC.count;
            if (n) {
                unsigned table=native_runtime_malloc(n*sizeof(native_audio_lyric_tag));
                AUDIO_LRC.tags=table;
                if (table) {
                    (void)native_audio_ParseLyrics(0);
                    native_audio_SortLyrics();
                    native_audio_JoinLyrics();
                    LOADED=1;
                } else AUDIO_LRC.count=0;
            }
        }
    }
    if (!memory) (void)native_fs_fclose(INPUT);
    release(&AUDIO_LRC.buffer);
    release(&AUDIO_LRC.line);
    release(&AUDIO_LRC.times);
    return accepted ? AUDIO_LRC.count : 0;
}
