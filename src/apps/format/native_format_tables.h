/* C33 printf constants and the two historical internal branch tables.
 * The branch PCs are data for the original code only. */
#ifndef NATIVE_FORMAT_TABLES_H
#define NATIVE_FORMAT_TABLES_H
#include <stddef.h>
#define ROM_DATA(n) __attribute__((used,section("." #n),aligned(4)))
struct FormatLimits {
    double ln2, inverse_sqrt_two, quiet_nan, infinity, negative_infinity, bound;
    char blank_fill[24], zero_fill[24];
};
struct OldFormatFlags { unsigned pc[17]; };
struct OldFormatConversions { unsigned pc[84]; };
struct FormatDigits {
    char lowercase[20], uppercase[20];
    double powers[10];
    unsigned exponent[10];
    char infinity[4], nan[4];
} __attribute__((packed,aligned(4)));
_Static_assert(sizeof(double)==8 && sizeof(unsigned)==4,"32-bit C33");
_Static_assert(sizeof(struct FormatLimits)==96,"limits");
_Static_assert(offsetof(struct FormatLimits,blank_fill)==48,"blank fill");
_Static_assert(offsetof(struct FormatLimits,zero_fill)==72,"zero fill");
_Static_assert(sizeof(struct OldFormatFlags)==68,"flag count");
_Static_assert(sizeof(struct OldFormatConversions)==336,"conversion count");
_Static_assert(sizeof(struct FormatDigits)==168,"digits");
_Static_assert(offsetof(struct FormatDigits,powers)==40,"powers");
_Static_assert(offsetof(struct FormatDigits,exponent)==120,"exponents");
_Static_assert(offsetof(struct FormatDigits,infinity)==160,"non-finite value names");

/* Each filler is twenty visible bytes followed by four NUL bytes. The
 * format core can use this declaration without defining a second bank. */
enum { BBK_FORMAT_LIMITS_ROM=0x02252470u, BBK_FORMAT_PAD_RUN=20 };
#define BBK_FORMAT_PAD(name) ((const char *)(BBK_FORMAT_LIMITS_ROM+offsetof(struct FormatLimits,name)))
_Static_assert(sizeof(((struct FormatLimits *)0)->blank_fill)==BBK_FORMAT_PAD_RUN+4,"blank tail");
_Static_assert(sizeof(((struct FormatLimits *)0)->zero_fill)==BBK_FORMAT_PAD_RUN+4,"zero tail");

#ifdef BBK_DEFINE_FORMAT_ROM
ROM_DATA(rom_format_limits)
const struct FormatLimits native_rom_format_limits={
    0x1.62e42fefa39efp-1, 0x1.6a09e667f3bcdp-1,
    __builtin_nan(""), __builtin_inf(), -__builtin_inf(), 3140000000.0,
    "                    ", "00000000000000000000"
};

ROM_DATA(rom_format_digits)
const struct FormatDigits native_rom_format_digits={
    "0123456789abcdef","0123456789ABCDEF",
    {1e256,1e128,1e64,1e32,1e16,1e8,1e4,1e2,1e1,1.0},
    {256,128,64,32,16,8,4,2,1,0},
    "Inf","NaN"
};
#endif /* BBK_DEFINE_FORMAT_ROM */
#endif
