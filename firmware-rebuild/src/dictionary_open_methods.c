/* Original ten OpenSource methods with their actual private CALL contract. */
#include "native_player_captions_rom.h"
#include "native_dictionary_labels_rom.h"
#include "native_dictionary_view_ram.h"
#include "native_dictionary_services.h"
int native_fs_access(const char *,int);
unsigned char native_dictionary_CheckSourcePath(const char *);
DICT_FN(native_dictionary_CheckSourcePath)
unsigned char native_dictionary_CheckSourcePath(const char *name)
{return native_fs_access(name,0)==-1?255:1;}
#define OPEN_METHOD(n,path,source_type) \
 DICT_FN(n) unsigned char n(int ignored,unsigned char *opened_type){ \
 (void)ignored;if(native_dictionary_CheckSourcePath((const char *)(path))==255)return 255; \
 (void)native_runtime_strcpy(BBK_DICT_VIEW_ADDR(current_path),(unsigned)(path));*opened_type=(source_type);return 8; }
OPEN_METHOD(native_dictionary_OpenBuiltin0,BBK_DICT_TEXT_ROM(contemporary_file),0)
OPEN_METHOD(native_dictionary_OpenBuiltin1,BBK_PLAYER_SHARED_TEXT(bilingual_file),0)
OPEN_METHOD(native_dictionary_OpenBuiltin2,BBK_DICT_TEXT_ROM(longman_file),0)
OPEN_METHOD(native_dictionary_OpenBuiltin3,BBK_DICT_TEXT_ROM(english_chinese_file),0)
OPEN_METHOD(native_dictionary_OpenBuiltin4,BBK_DICT_TEXT_ROM(modern_chinese_file),1)
OPEN_METHOD(native_dictionary_OpenBuiltin5,BBK_DICT_FILES_ROM(idiom_file),1)
OPEN_METHOD(native_dictionary_OpenBuiltin6,BBK_DICT_TEXT_ROM(phrase_file),0)
OPEN_METHOD(native_dictionary_OpenBuiltin7,BBK_DICT_TEXT_ROM(new_words_file),1)
OPEN_METHOD(native_dictionary_OpenBuiltin8,BBK_DICT_TEXT_ROM(chinese_english_file),1)
OPEN_METHOD(native_dictionary_OpenBuiltin9,BBK_PLAYER_SHARED_TEXT(classic_file),1)
