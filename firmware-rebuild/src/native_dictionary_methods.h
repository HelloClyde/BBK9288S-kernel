/* Exact private ROM table contract, independent of GUI helper definitions. */
#ifndef NATIVE_DICTIONARY_METHODS_H
#define NATIVE_DICTIONARY_METHODS_H
typedef unsigned char (*native_dictionary_open_proc)(int,unsigned char *);
extern native_dictionary_open_proc const native_dictionary_open_methods[10];
_Static_assert(sizeof(native_dictionary_open_methods)==40,"ten original pointer slots");
_Static_assert(__builtin_types_compatible_p(native_dictionary_open_proc,
    unsigned char (*)(int,unsigned char *)),"private dictionary callback ABI");
#define DICT_OPEN_DECL(n) unsigned char native_dictionary_OpenBuiltin##n(int,unsigned char *);
DICT_OPEN_DECL(0) DICT_OPEN_DECL(1) DICT_OPEN_DECL(2) DICT_OPEN_DECL(3) DICT_OPEN_DECL(4)
DICT_OPEN_DECL(5) DICT_OPEN_DECL(6) DICT_OPEN_DECL(7) DICT_OPEN_DECL(8) DICT_OPEN_DECL(9)
#undef DICT_OPEN_DECL
unsigned char native_dictionary_CheckSourcePath(const char *);
unsigned char native_dictionary_OpenSource(int,const char *,unsigned char);
#endif
