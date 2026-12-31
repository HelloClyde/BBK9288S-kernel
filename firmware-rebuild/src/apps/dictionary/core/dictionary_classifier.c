/* SPDX-License-Identifier: Apache-2.0 */
/* Complete original15+26 instruction policies. Unproduced short-read byte is
 * deliberately not seeded; only a real fread byte supplies a defined result. */
#include "native_dictionary_classifier.h"
#define CLASS_FN(n) __attribute__((noinline,used,section(".c_" #n)))
static const char classifier_read_mode[]="rb";
static const char classifier_open_error[]="\xce\xc4\xbc\xfe\xb4\xf2\xbf\xaa\xb4\xed\xce\xf3";
CLASS_FN(native_dictionary_ClassifyPath)
unsigned native_dictionary_ClassifyPath(const char *path,unsigned raw_kind)
{
    unsigned kind=(unsigned char)raw_kind;
    if(kind>9u)return native_dictionary_ClassifyExternalPath(path);
    unsigned result;
    native_dictionary_classify_methods[kind](&result);
    return result;
}
CLASS_FN(native_dictionary_ClassifyExternalPath)
unsigned native_dictionary_ClassifyExternalPath(const char *path)
{
    unsigned char original_local[4];
    struct u_FAT_FILE *stream=native_fs_fopen(path,classifier_read_mode);
    if(stream){
        (void)native_fs_fseek(stream,0x1040L,0);
        (void)native_fs_fread(original_local,1L,1L,stream);
        (void)native_fs_fclose(stream);
        return original_local[0];
    }
    (void)native_dictionary_ErrorMessage(classifier_open_error);
    return ~0u;
}
