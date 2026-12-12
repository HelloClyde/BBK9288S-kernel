#include "native_dictionary_services.h"
DICT_FN(native_dictionary_OpenSource)
unsigned char native_dictionary_OpenSource(int window,const char *name,unsigned char kind)
{
    if(kind<=9){
        unsigned char source_type;
        unsigned char result=native_dictionary_open_methods[kind](window,&source_type);
        DICT_BYTE(0x2387494u)=result;
        if(result==255)return 255;
        DICT_BYTE(0x238739bu)=source_type;
        return source_type;
    }
    if(!dictionary_backend_OpenExternalSource(name,1))return 255;
    return DICT_BYTE(0x238739bu);
}
