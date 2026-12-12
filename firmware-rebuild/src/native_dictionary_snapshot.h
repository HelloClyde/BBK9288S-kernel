/* Private original dictionary snapshot ABI. No SDK public slot invented. */
#ifndef NATIVE_DICTIONARY_SNAPSHOT_DRAFT_H
#define NATIVE_DICTIONARY_SNAPSHOT_DRAFT_H
#include "native_dictionary_dialog.h"
#undef FN
#include "gui_gal_driver_completion.h"
unsigned native_dictionary_AllocateSnapshot(void);
void native_dictionary_RestoreSnapshot(unsigned);
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_AllocateSnapshot),__typeof__(&dictionary_dialog_AllocateSnapshot)),"sealed dialog allocator boundary");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_RestoreSnapshot),__typeof__(&dictionary_dialog_RestoreSnapshot)),"sealed dialog restore boundary");
#endif
