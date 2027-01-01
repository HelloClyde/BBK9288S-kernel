/* SPDX-License-Identifier: Apache-2.0 - PEN offset-table loading and state.
 * Private model input is not included in this source. This recovery preserves
 * factory validation and field writes; malformed bounds remain unsupported
 * and are reviewed statically, never executed as native failure experiments. */
#include "native_pen_capture_ram.h"
#include "native_ime_state_ram.h"
#include "native_ime_resources.h"
#include "native_pen_model.h"
#include "native_gui_ime.h"
#include "native_subsystems.h"
#include "native_runtime.h"
long native_fs_ftell(struct u_FAT_FILE*);
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define PW(a) (*(volatile unsigned*)(a))
static unsigned model_u16(const unsigned char *p){return *(const unsigned short*)p;}
static int model_s16(const unsigned char *p){return *(const short*)p;}

FN(native_pen_ParseModel)
int native_pen_ParseModel(native_pen_context *context,unsigned capacity,const unsigned char *image)
{
    (void)capacity;
    native_pen_model_state *state=&context->model;
    const int *offsets=(const int*)image;
    state->field8=0;
    if(offsets[0]!=40)return 7;
    if(offsets[3]>=offsets[4])return 20;
    if(offsets[4]>=offsets[5])return 21;
    if(offsets[5]>=offsets[6])return 22;
    if(offsets[8]>=offsets[9])return 25;
    const unsigned char *first=image+offsets[0];
    state->field10=(unsigned short)model_u16(first);
    int tail=model_s16(first+2);
    state->field12=(unsigned short)model_u16(first+4);
    state->field14=(unsigned short)model_u16(first+6);
    state->data16=first+8;
    const unsigned char *second=first+8+(int)(short)state->field12*(int)(short)state->field14*2;
    int format=model_s16(image+offsets[8]+2);
    if(format<=768)second+=tail;
    else if(format<=1087)second+=66;
    else if(format==1088)second+=64;
    state->data20=second;
    const unsigned char *table=image+offsets[1];
    state->field44=(unsigned short)model_u16(table);table+=2;
    state->data48=table;
    table+=(int)(short)state->field44*(int)(short)state->field14;
    state->data52=table;
    table+=((int)(short)state->field44+1)*2;
    state->data56=table;
    state->data28=image+offsets[2];state->data32=state->data28;
    table=image+offsets[3];state->data88=table;
    table+=90;state->data92=table;table+=90;state->data96=table;
    table+=364;state->data100=table;
    state->data104=image+offsets[4];
    state->data108=image+offsets[4]+state->field10*2u;
    state->data84=image+offsets[5];state->field24=8;
    if(offsets[8]!=offsets[9]){
        table=image+offsets[8];state->data72=table;state->field80=0;
        unsigned mask=1;
        for(unsigned i=0;i<16;++i){
            if((unsigned)model_s16(table+4)&mask)++state->field80;
            mask=(mask<<1)&65534u;
        }
        state->field116=((unsigned)model_s16(table+8)<<16)+(unsigned)model_s16(table+6);
        int words=(short)((unsigned short)offsets[9]-(unsigned short)offsets[8]);
        if((words>>1)>5)state->field24=(unsigned short)(model_u16(table+10)+8u);
    }else{state->data72=0;state->field80=1;}
    state->field112=512;state->field120=1;state->field122=6;
    state->field124=1400;state->field126=10;return 0;
}

FN(native_pen_SetModelQuality)
int native_pen_SetModelQuality(short value,native_pen_context *context)
{
    native_pen_model_state *s=&context->model;
    unsigned samples=6,threshold=1400;
    switch(value){
    case 0:samples=12;threshold=2700;break;
    case 1:samples=10;threshold=2200;break;
    case 2:samples=9;threshold=2000;break;
    case 3:samples=8;threshold=1800;break;
    case 4:samples=7;threshold=1600;break;
    case 6:samples=5;threshold=1200;break;
    case 7:samples=4;threshold=1000;break;
    case 8:samples=3;threshold=800;break;
    case 9:samples=2;threshold=600;break;
    case 10:samples=1;threshold=200;break;
    case 999:samples=120;threshold=20000;break;
    default:break;
    }
    s->field122=(unsigned short)samples;s->field124=(unsigned short)threshold;return 0;
}

FN(native_pen_LoadFile)
int native_pen_LoadFile(const char *filename)
{
    if(PW(PEN_STATE_ADDR(loaded)))return -1;
    struct u_FAT_FILE *file=native_fs_fopen(filename,(const char*)0x222fa78u);
    if(!file)return -1;
    native_fs_fseek(file,0,2);unsigned length=(unsigned)native_fs_ftell(file);
    if(!length){native_fs_fclose(file);return -1;}
    unsigned memory=native_runtime_malloc(length);PW(PEN_STATE_ADDR(model_data))=memory;
    if(!memory){native_fs_fclose(file);return -1;}
    native_fs_fseek(file,0,0);
    if(native_fs_fread((void*)memory,1,length,file)!=length){
        native_runtime_free(memory);PW(PEN_STATE_ADDR(model_data))=0;native_fs_fclose(file);return -1;
    }
    native_fs_fclose(file);
    native_pen_context *context=(native_pen_context*)PEN_STATE_ADDR(context);
    short result=(short)native_pen_ParseModel(context,sizeof(*context),(const unsigned char*)PW(PEN_STATE_ADDR(model_data)));
    if(!result){
        native_pen_ContextSetWord1648((unsigned)(int)(short)PW(PEN_STATE_ADDR(recognition_mask)),context);
        native_pen_SetModelQuality(result,context);PW(PEN_STATE_ADDR(loaded))=1;return result;
    }
    native_runtime_free(PW(PEN_STATE_ADDR(model_data)));PW(PEN_STATE_ADDR(model_data))=0;return -1;
}

FN(native_pen_ReleaseContext)
int native_pen_ReleaseContext(native_pen_context *context)
{
    /* The factory body is exactly r4=0;ret. No model callbacks or cleanup. */
    (void)context;return 0;
}
FN(native_pen_UnloadFile)
void native_pen_UnloadFile(void)
{
    if(!PW(PEN_STATE_ADDR(loaded)))return;
    native_pen_ReleaseContext((native_pen_context*)PEN_STATE_ADDR(context));
    if(PW(PEN_STATE_ADDR(model_data)))native_runtime_free(PW(PEN_STATE_ADDR(model_data)));
    PW(PEN_STATE_ADDR(model_data))=0;PW(PEN_STATE_ADDR(loaded))=0;
}
FN(native_pen_SetWord5fc0)
void native_pen_SetWord5fc0(int value)
{
    PW(PEN_STATE_ADDR(recognition_mask))=(unsigned)value;
    if(PW(PEN_STATE_ADDR(loaded)))native_pen_ContextSetWord1648((unsigned)(int)(short)value,(void*)PEN_STATE_ADDR(context));
}
FN(native_gui_ime_LoadDefaultPen)
int native_gui_ime_LoadDefaultPen(void)
{
    int result=native_pen_LoadFile((const char*)IME_KEY(pen_path));
    PW(IME_BOOT_ADDR(pen_status))=(unsigned)result;return result;
}
