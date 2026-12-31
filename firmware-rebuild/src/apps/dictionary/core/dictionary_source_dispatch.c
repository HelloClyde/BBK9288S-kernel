#include "native_dictionary_view_ram.h"
#include "native_dictionary_external_source.h"
DICT_FN(native_dictionary_OpenSource)
unsigned char native_dictionary_OpenSource(int window,const char *name,unsigned char kind)
{
    if(kind<=9){
        unsigned char source_type;
        unsigned char result=native_dictionary_open_methods[kind](window,&source_type);
        DICT_BYTE(BBK_DICT_ROWS_ADDR(open_result))=result;
        if(result==255)return 255;
        DICT_BYTE(BBK_DICT_VIEW_ADDR(language))=source_type;
        return source_type;
    }
    if(!native_dictionary_OpenExternalSource(name,1))return 255;
    return DICT_BYTE(BBK_DICT_VIEW_ADDR(language));
}
