/* Real C33 variadic callers. This is a test caller, not a stand-in formatter. */
#include <stdarg.h>
/* Project contracts, independently checked against the actual C definitions.
 * The original SDK package does not contain its referenced stdio.h. */
extern int native_runtime_sprintf(char *,const char *,...);
extern int native_format_sprintf_words(unsigned,unsigned,...);
typedef int (*format_pointer)(char *,const char *,...);
typedef int (*format_word_pointer)(unsigned,unsigned,...);
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_runtime_sprintf),format_pointer),"typed character pointer contract");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_format_sprintf_words),format_word_pointer),"legacy address-word adapter contract");
_Static_assert(!__builtin_types_compatible_p(format_pointer,format_word_pointer),"equal machine width does not establish C type compatibility");
_Static_assert(sizeof(va_list)==4,"actual pinned C33 va_list cursor width");
__attribute__((used,noinline))
int format_probe_integer(format_pointer function,char *destination,const char *format,const char *text)
{ return function(destination,format,-17,0xfedcba98u,text,'Z',12,5,73u); }
__attribute__((used,noinline))
int format_probe_float(format_pointer function,char *destination,const char *format)
{ return function(destination,format,1.25,-0.125,1e20); }
__attribute__((used,noinline))
int format_probe_words(format_word_pointer function,unsigned destination,unsigned format,unsigned text)
{ return function(destination,format,-17,0xfedcba98u,text,'Z',12,5,73u); }
