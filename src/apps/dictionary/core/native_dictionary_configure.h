/* Private Configure table2206688 and its complete shared supplier contracts. */
#ifndef NATIVE_DICTIONARY_CONFIGURE_H
#define NATIVE_DICTIONARY_CONFIGURE_H
#include "native_sprintf.h"
#include "native_runtime.h"
#include "native_runtime_integer.h"
#include "fs_read_queries_abi.h"
#include "fs_attributes_abi.h"
#include "native_gui_messagebox_api.h"
typedef struct native_dictionary_source_record {
    unsigned word0,word4,table_a;
    unsigned short count_a_raw,opaque14;
    unsigned table_b;
    unsigned short count_b_raw,opaque22;
    unsigned word24;
    const char *file_name;
    unsigned word32,word36;
} native_dictionary_source_record;
_Static_assert(sizeof(native_dictionary_source_record)==40,"actual record40");
_Static_assert(__builtin_offsetof(native_dictionary_source_record,count_a_raw)==12 &&
    __builtin_offsetof(native_dictionary_source_record,table_b)==16 &&
    __builtin_offsetof(native_dictionary_source_record,count_b_raw)==20 &&
    __builtin_offsetof(native_dictionary_source_record,file_name)==28 &&
    __builtin_offsetof(native_dictionary_source_record,word32)==32 &&
    __builtin_offsetof(native_dictionary_source_record,word36)==36,"actual record byte fields");
typedef void (*native_dictionary_configure_proc)(unsigned,unsigned char *);
void native_dictionary_ConfigureBuiltin0(unsigned,unsigned char *);
void native_dictionary_ConfigureBuiltin1(unsigned,unsigned char *);
void native_dictionary_ConfigureBuiltin2(unsigned,unsigned char *);
void native_dictionary_ConfigureBuiltin3(unsigned,unsigned char *);
void native_dictionary_ConfigureBuiltin4(unsigned,unsigned char *);
void native_dictionary_ConfigureBuiltin5(unsigned,unsigned char *);
void native_dictionary_ConfigureBuiltin6(unsigned,unsigned char *);
void native_dictionary_ConfigureBuiltin7(unsigned,unsigned char *);
void native_dictionary_ConfigureBuiltin8(unsigned,unsigned char *);
void native_dictionary_ConfigureBuiltin9(unsigned,unsigned char *);
extern native_dictionary_configure_proc const native_dictionary_configure_methods[10];
unsigned native_dictionary_LoadConfiguration(const char *,native_dictionary_source_record *,unsigned raw_subsource);
int native_dictionary_ActivateSource(const native_dictionary_source_record *);
int native_dictionary_ActivateBufferedSource(const native_dictionary_source_record *,unsigned raw_capacity);
/* Existing providers, not redefined. */
int native_dictionary_ErrorMessage(const char *);
#endif
