/* SPDX-License-Identifier: Apache-2.0 - observed native PEN record layout.
 * These are data records, not executable/function-pointer interfaces. Names
 * with byte offsets remain intentionally neutral pending semantic recovery. */
#ifndef NATIVE_PEN_MODEL_H
#define NATIVE_PEN_MODEL_H
#include <stddef.h>
typedef struct native_pen_model_state {
    unsigned field0,field4;
    unsigned short field8,field10,field12,field14;
    const unsigned char *data16,*data20;
    unsigned short field24,padding26;
    const unsigned char *data28,*data32;
    unsigned field36,field40;
    unsigned short field44,padding46;
    const unsigned char *data48,*data52,*data56;
    unsigned field60,field64,field68;
    const unsigned char *data72;
    unsigned field76;
    unsigned short field80,padding82;
    const unsigned char *data84,*data88,*data92,*data96,*data100,*data104,*data108;
    unsigned field112,field116;
    unsigned short field120,field122,field124,field126;
} native_pen_model_state;
typedef struct native_pen_context {
    unsigned char working[1536];
    native_pen_model_state model;
    unsigned char trailing[384];
} native_pen_context;
_Static_assert(sizeof(native_pen_model_state)==128,"PEN model-state view128");
_Static_assert(offsetof(native_pen_context,model)==1536,"PEN model state1536");
_Static_assert(offsetof(native_pen_model_state,data108)==108,"PEN data108");
_Static_assert(offsetof(native_pen_model_state,field112)==112,"PEN recognition mask112");
_Static_assert(sizeof(native_pen_context)==2048,"PEN workspace2048");
int native_pen_ParseModel(native_pen_context*,unsigned,const unsigned char*);
int native_pen_SetModelQuality(short,native_pen_context*);
int native_pen_ReleaseContext(native_pen_context*);
int native_pen_LoadFile(const char*);
void native_pen_UnloadFile(void);
#endif
