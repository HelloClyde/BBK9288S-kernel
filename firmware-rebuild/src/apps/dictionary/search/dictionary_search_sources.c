/* SPDX-License-Identifier: Apache-2.0
 * 0204c59a, 0204c4ae. Parallel arrays carry the source numbers and rows;
 * the third output is a concatenation of NUL-terminated display lines.
 */
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_panel_ram.h"
#include "native_dictionary_catalog_ram.h"
#include "native_dictionary_view_ram.h"
#include "native_dictionary_query_controllers.h"
#include "native_dictionary_query_text.h"
#include "native_dictionary_external_source.h"
#include "native_dictionary_viewer.h"
#define W(a) DICT_WORD(a)
#define B(a) DICT_BYTE(a)
#define H(a) (*(volatile unsigned short *)(unsigned)(a))
int native_dictionary_FindFirstText(const char *,unsigned char *);
unsigned native_dictionary_ConfigureSource(const char *,unsigned,unsigned);
const char *native_dictionary_SourceName(unsigned);

static void letters_only(unsigned char *out,unsigned p)
{
    while(B(p)){
        unsigned c=B(p);
        if(c-'a'<=25u)*out++=(unsigned char)c;
        else{
            c=B(p);
            if(c-'A'<=25u)*out++=(unsigned char)(c+32u);
        }
        ++p;
    }
}

DICT_FN(native_dictionary_CompareSearchText)
int native_dictionary_CompareSearchText(const char *query,const unsigned char *word)
{
    unsigned char actual[100],wanted[100];
    native_runtime_memset((unsigned)actual,0,100);
    native_runtime_memset((unsigned)wanted,0,100);
    if((signed char)B((unsigned)query)<0){
        unsigned length=native_runtime_strlen((unsigned)query);
        return native_runtime_strncmp((unsigned)query,(unsigned)word,length);
    }
    letters_only(actual,(unsigned)word);
    letters_only(wanted,(unsigned)query);
    return native_runtime_strcmp((unsigned)actual,(unsigned)wanted);
}

typedef struct {
    unsigned cursor,kinds,rows,count;
    const char *query;
} matches;

static void append(matches *out,unsigned kind,unsigned row,const unsigned char *word,int initial)
{
    W(out->rows+4u*out->count)=row;
    H(out->kinds+2u*out->count)=(unsigned short)kind;
    unsigned label=kind<10 ? W(BBK_DICT_NAMES_RAM(source_labels)+4u*kind) : (unsigned)native_dictionary_SourceName(11);
    native_runtime_strcpy(out->cursor,label);
    out->cursor+=native_runtime_strlen(out->cursor);
    B(out->cursor)=':';
    ++out->cursor;
    native_runtime_strcpy(out->cursor,(unsigned)word);
    /* The first builtin result measures the source, all others the copy. */
    out->cursor+=1u+native_runtime_strlen(initial && kind<10 ? (unsigned)word : out->cursor);
    ++out->count;
}

static void collect(matches *out,unsigned kind,const char *query,unsigned char *words)
{
    unsigned row=(unsigned)native_dictionary_FindFirstText(query,words);
    if(row==~0u)return;
    append(out,kind,row,words,1);
    if((short)native_dictionary_ReadText((int)(row+1u),words,3000,20)==-1)return;
    while(!native_dictionary_CompareSearchText(out->query,words)){
        ++row;
        append(out,kind,row,words,0);
        words+=1u+native_runtime_strlen((unsigned)words);
    }
}

DICT_FN(native_dictionary_SearchSources)
int native_dictionary_SearchSources(unsigned state,unsigned char language)
{
    unsigned char words[3000];
    char path[520];
    matches out;
    out.count=0;
    out.query=(const char *)W(state+8);
    if(B((unsigned)out.query)==' ')return 0;
    out.cursor=W(state+16);
    out.kinds=W(state+4);
    out.rows=W(state+32);
    unsigned paths=W(state+12);
    unsigned limit=(unsigned char)(H(state+28)+10u);
    const char *builtin=(const char *)BBK_DICT_CONFIG_ROM(empty);
    for(unsigned kind=0;kind<10;++kind){
        if(native_dictionary_ClassifyPath(builtin,kind)!=language)continue;
        if(!(W(BBK_DICT_MENU_ADDR(installed))&(1u<<kind)))continue;
        if(!(unsigned char)native_dictionary_ConfigureSource(builtin,kind,0))continue;
        collect(&out,kind,out.query,words);
    }
    for(unsigned kind=10;kind<limit;++kind){
        native_runtime_strcpy((unsigned)path,paths+256u*(kind-10u));
        if(!native_dictionary_OpenExternalSource(path,0)){
            native_dictionary_ErrorMessage((const char *)BBK_DICT_ERRORS_ROM(search_error));
            return -1;
        }
        if(B(BBK_DICT_VIEW_ADDR(language))!=language)continue;
        native_dictionary_ConfigureSource(path,11,0);
        collect(&out,kind,(const char *)W(state+8),words);
    }
    return (int)out.count;
}
