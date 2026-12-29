/* SPDX-License-Identifier: Apache-2.0
 * Private input records in the first fixed GUI const bank. These are data
 * descriptions, not host pointers. The builder verifies the complete local
 * image, emits initializers in memory and checks addresses and section flags.
 */
#ifndef NATIVE_GUI_ROM_DATA_H
#define NATIVE_GUI_ROM_DATA_H
#include <stddef.h>
struct GuiResourceImage {
    unsigned short structure_size, data_offset;
    unsigned char type, bit_count, compression, attributes;
    unsigned short width, height;
    unsigned bytes;
};
struct GuiVbfRecord {
    unsigned name;
    unsigned char max_width, average_width;
    unsigned short reserved;
    unsigned height, descent;
    unsigned char first, last, fallback, pad;
    unsigned offsets, widths, bitmap, trailing;
};
struct GuiIconDirEntry {
    unsigned char width, height, colors, reserved;
    unsigned short planes, bit_count;
    unsigned length, offset;
} __attribute__((packed));
struct GuiIconDirectory {
    unsigned short reserved, type, count;
    struct GuiIconDirEntry entries[2];
} __attribute__((packed));
struct GuiDibHeader {
    unsigned size;
    int width, height;
    unsigned short planes, bits;
    unsigned compression, image_bytes;
    int horizontal_ppm, vertical_ppm;
    unsigned colors, important_colors;
} __attribute__((packed));
struct GuiIcon16 {
    struct GuiDibHeader dib;
    unsigned char palette[64], xor_rows[128], and_rows[64];
} __attribute__((packed));
struct GuiIcon32 {
    struct GuiDibHeader dib;
    unsigned char palette[64], xor_rows[512], and_rows[128];
} __attribute__((packed));
struct GuiIconPair {
    struct GuiIconDirectory directory;
    struct GuiIcon16 first, second;
    unsigned short pad;
} __attribute__((packed));
struct GuiDefaultIconPair {
    struct GuiIconDirectory directory;
    struct GuiIcon32 first;
    struct GuiIcon16 second;
    unsigned short pad;
} __attribute__((packed));

/* Each row uses byte strings in firmware byte order. The 12-pixel Chinese
 * glyphs are 12 rows of two bytes. The 16-pixel set uses 16 such rows. */
struct GuiRawFonts {
    unsigned char narrow_12x24[127][48], alternate_12x24[127][48];
    unsigned char narrow_8x16[127][16], alternate_8x16[256][16];
    unsigned char narrow_6x12[127][12], alternate_6x12[127][12];
    unsigned char symbol_12x12[9*94][24], letter_12x12[72*94][24];
};
struct GuiGbkFont { unsigned char glyph[126*190][32]; };
struct GuiVariableFont {
    unsigned char bitmap[2992];
    unsigned short offsets[224];
    unsigned char widths[224];
    struct GuiVbfRecord descriptor;
    unsigned char name[40];
};
struct GuiRelatedIndex { unsigned char encoded[2]; unsigned short first; };
struct GuiPinyinIndex { unsigned char key[6]; unsigned short first; };
struct GuiStrokeIndex { unsigned char key[5]; unsigned short first; } __attribute__((packed));
struct GuiImeCharacterTables {
    unsigned char page[60][2];
    struct GuiRelatedIndex related[2966];
    unsigned char related_text[27653][2];
    struct GuiPinyinIndex pinyin[441];
    unsigned char pinyin_text[11506][2];
    unsigned short wubi_start[26], wubi_second[25][26], wubi_suffix[13612];
    unsigned short wubi_block[851];
    unsigned char wubi_count[13612], wubi_text[29019][2];
    struct GuiStrokeIndex stroke[1328];
    unsigned char stroke_text[8911][2];
    unsigned char punctuation[32], paired_punctuation[34][2];
};
struct GuiImeRectangle { int left, top, right, bottom; };
struct GuiImeKeys {
    struct GuiImeRectangle key_areas[7];
    unsigned char left[4], right[4], command[8];
    unsigned short strokes[6];
    unsigned char uppercase[44], lowercase[44], digits[16], stroke_keys[8];
    unsigned char labels[9][10], label_pad[2];
    unsigned short panel_y[9], panel_pad;
    unsigned mode_masks[9];
    unsigned char pen_path[20], listbox_class[8], empty_title[4];
};
#define GUI_ASSERT_FIELD(type, field, at) _Static_assert(offsetof(struct type,field)==(at),#type "." #field)
_Static_assert(sizeof(struct GuiResourceImage)==16,"BMP header");
_Static_assert(sizeof(struct GuiIconPair)==632 && sizeof(struct GuiDefaultIconPair)==1080,"ICO pair");
_Static_assert(sizeof(struct GuiRawFonts)==0x20ccf7c-0x209b234,"Raw font bank");
_Static_assert(sizeof(struct GuiGbkFont)==0x218f150-0x20d40d0,"GBK font bank");
_Static_assert(sizeof(struct GuiVariableFont)==0x20ce22c-0x20cd390,"VBF bank");
GUI_ASSERT_FIELD(GuiVariableFont,offsets,0x20cdf40-0x20cd390);
GUI_ASSERT_FIELD(GuiVariableFont,widths,0x20ce100-0x20cd390);
GUI_ASSERT_FIELD(GuiVariableFont,descriptor,0x20ce1e0-0x20cd390);
GUI_ASSERT_FIELD(GuiRawFonts,narrow_8x16,0x209e1d4-0x209b234);
GUI_ASSERT_FIELD(GuiRawFonts,symbol_12x12,0x20a05ac-0x209b234);
GUI_ASSERT_FIELD(GuiRawFonts,letter_12x12,0x20a54fc-0x209b234);
_Static_assert(sizeof(struct GuiImeCharacterTables)==222976,"IME character bank");
GUI_ASSERT_FIELD(GuiImeCharacterTables,related,120);
GUI_ASSERT_FIELD(GuiImeCharacterTables,related_text,11984);
GUI_ASSERT_FIELD(GuiImeCharacterTables,pinyin,67290);
GUI_ASSERT_FIELD(GuiImeCharacterTables,pinyin_text,70818);
GUI_ASSERT_FIELD(GuiImeCharacterTables,wubi_start,93830);
GUI_ASSERT_FIELD(GuiImeCharacterTables,wubi_second,93882);
GUI_ASSERT_FIELD(GuiImeCharacterTables,wubi_suffix,95182);
GUI_ASSERT_FIELD(GuiImeCharacterTables,wubi_block,122406);
GUI_ASSERT_FIELD(GuiImeCharacterTables,wubi_count,124108);
GUI_ASSERT_FIELD(GuiImeCharacterTables,wubi_text,137720);
GUI_ASSERT_FIELD(GuiImeCharacterTables,stroke,195758);
GUI_ASSERT_FIELD(GuiImeCharacterTables,stroke_text,205054);
_Static_assert(sizeof(struct GuiImeKeys)==0x21cd724-0x21cd574,"IME keys");
GUI_ASSERT_FIELD(GuiImeKeys,labels,0x21cd670-0x21cd574);
GUI_ASSERT_FIELD(GuiImeKeys,mode_masks,0x21cd6e0-0x21cd574);
#undef GUI_ASSERT_FIELD
#endif

