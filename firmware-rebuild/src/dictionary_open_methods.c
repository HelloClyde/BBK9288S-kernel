/* Original ten OpenSource methods with their actual private CALL contract. */
#include "native_dictionary_services.h"
int native_fs_access(const char *,int);
unsigned char native_dictionary_CheckSourcePath(const char *);
DICT_FN(native_dictionary_CheckSourcePath)
unsigned char native_dictionary_CheckSourcePath(const char *name)
{return native_fs_access(name,0)==-1?255:1;}
#define OPEN_METHOD(n,path,source_type) \
 DICT_FN(n) unsigned char n(int ignored,unsigned char *opened_type){ \
 (void)ignored;if(native_dictionary_CheckSourcePath((const char *)(path))==255)return 255; \
 (void)native_runtime_strcpy(0x2386d80u,(unsigned)(path));*opened_type=(source_type);return 8; }
OPEN_METHOD(native_dictionary_OpenBuiltin0,0x2206bd8u,0)
OPEN_METHOD(native_dictionary_OpenBuiltin1,0x22340a0u,0)
OPEN_METHOD(native_dictionary_OpenBuiltin2,0x2206c8cu,0)
OPEN_METHOD(native_dictionary_OpenBuiltin3,0x2206cecu,0)
OPEN_METHOD(native_dictionary_OpenBuiltin4,0x2206cccu,1)
OPEN_METHOD(native_dictionary_OpenBuiltin5,0x21e8f68u,1)
OPEN_METHOD(native_dictionary_OpenBuiltin6,0x2206b98u,0)
OPEN_METHOD(native_dictionary_OpenBuiltin7,0x2206cacu,1)
OPEN_METHOD(native_dictionary_OpenBuiltin8,0x2206bb8u,1)
OPEN_METHOD(native_dictionary_OpenBuiltin9,0x22340c0u,1)
