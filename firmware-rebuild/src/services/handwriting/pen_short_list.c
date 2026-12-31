/* SPDX-License-Identifier: Apache-2.0 */
#include "native_pen_capture_ram.h"
#include "native_pen_recognition.h"
#define PEN_FN(n) __attribute__((used,noinline,section(".c_" #n)))

PEN_FN(native_pen_ClearWord5fb4)
void native_pen_ClearWord5fb4(void)
{
    *(volatile unsigned *)PEN_STATE_ADDR(region_count)=0;
}

PEN_FN(native_pen_RecognizeLimited)
int native_pen_RecognizeLimited(unsigned char *samples,unsigned unused,int requested,
        unsigned short *labels,unsigned short *scores,native_pen_context *ctx)
{
    (void)unused;
    if(samples[0]==0xff && samples[1]==0xff)return 1;
    int count=(short)requested;
    /* The evaluator reads scores[count-1]. Reject nonpositive counts
     * before entering that invalid domain in C. */
    if(count<=0)return 1;
    if(count>30)count=30;
    ctx->model.field126=(unsigned short)count;
    native_pen_NormalizeStrokeFeatures(samples,0,ctx);
    native_pen_ExtractDirectionFeatures(samples,0,ctx);
    native_pen_EvaluateCandidates(labels,ctx);
    if(scores){
        for(int i=0;i<count;i++){
            unsigned lo=ctx->working[2*i];
            unsigned hi=ctx->working[2*i+1];
            scores[i]=(unsigned short)(lo|(hi<<8));
        }
    }
    return 0;
}
