/* SPDX-License-Identifier: Apache-2.0
 * Native2076c9a..20771e4: projected coarse groups, primary/optional candidate
 * scoring, character-code deduplication and penalty sorting. Model addresses
 * remain typed data views; no model bytes are executable callbacks. */
#include "native_pen_evaluator.h"
#include "native_pen_math.h"
static unsigned rank_word(const unsigned char *p){return(unsigned)p[0]|(unsigned)p[1]<<8;}
static int rank_signed_word(const unsigned char *p){unsigned v=rank_word(p);return v<32768u?(int)v:(int)v-65536;}
static void rank_store(unsigned char *p,unsigned value){p[0]=(unsigned char)value;p[1]=(unsigned char)(value>>8);}
static int rank_signed_byte(unsigned value){return value<128u?(int)value:(int)value-256;}
static unsigned rank_lookup(const unsigned char *table,unsigned projected,unsigned code)
{
    short difference=(short)((int)projected-rank_signed_byte(code));
    return rank_word(table+(int)difference*2);
}
/* The factory sums groups of eight in signed16 bits, then adds each signed
 * subtotal to unsigned32 and compares against the current last score. This
 * wrapping and its group boundary are intentional compatibility behavior. */
static unsigned rank_distance8(const unsigned char *projected,const unsigned char *code,int dimensions,const unsigned char *lookup,unsigned limit)
{
    unsigned total=0;
    int feature=0;
    do{
        unsigned chunk=0;
        for(unsigned lane=0;lane<8;++lane){chunk=(chunk+rank_lookup(lookup,rank_word(projected),*code++))&65535u;projected+=2;}
        int signed_chunk=chunk<32768u?(int)chunk:(int)chunk-65536;
        total+=(unsigned)signed_chunk;feature+=8;
        if(total>=limit)break;
    }while(feature<dimensions);
    return total;
}
static unsigned rank_distance_plain(const unsigned char *projected,const unsigned char *code,int dimensions,const unsigned char *lookup,unsigned limit)
{
    unsigned total=0;
    for(int feature=0;feature<dimensions;++feature){total+=rank_lookup(lookup,rank_word(projected),*code++);projected+=2;if(total>=limit)break;}
    return total;
}
static int rank_position(const unsigned char *scores,int count,unsigned cost)
{
    int position=0;while(position<count-1&&cost>=rank_word(scores+position*2))++position;return position;
}
static void rank_insert_group(unsigned char *scores,unsigned char *groups,int count,int position,unsigned cost,unsigned group)
{
    for(int row=count-1;row>position;--row){rank_store(scores+row*2,rank_word(scores+(row-1)*2));rank_store(groups+row*2,rank_word(groups+(row-1)*2));}
    rank_store(scores+position*2,cost);rank_store(groups+position*2,group);
}
/* Return1 when an existing character was already earlier than its new score.
 * Optional-table insertion deliberately leaves the destination ID untouched,
 * matching the native later penalty-index behavior. */
static int rank_insert_character(unsigned char *scores,unsigned char *labels,unsigned char *indices,int count,int position,unsigned cost,unsigned code,unsigned index,int write_index)
{
    int duplicate=0;
    while(duplicate<count-1&&rank_word(labels+duplicate*2)!=code)++duplicate;
    if(duplicate<position)return 1;
    if(!write_index&&duplicate==position){rank_store(scores+position*2,cost);return 2;}
    for(int row=duplicate;row>position;--row){
        rank_store(scores+row*2,rank_word(scores+(row-1)*2));
        rank_store(labels+row*2,rank_word(labels+(row-1)*2));
        rank_store(indices+row*2,rank_word(indices+(row-1)*2));
    }
    rank_store(scores+position*2,cost);rank_store(labels+position*2,code);
    if(write_index)rank_store(indices+position*2,index);
    return duplicate==position?2:0;
}
__attribute__((used,noinline,section(".c_native_pen_EvaluateCandidates")))
void native_pen_EvaluateCandidates(unsigned short *output,native_pen_context *context)
{
    native_pen_model_state *model=&context->model;
    unsigned char *scores=context->working,*groups=context->working+256,*indices=context->working+512;
    unsigned char *projected=context->working+(short)model->field12*2;
    unsigned char *labels=(unsigned char*)output;
    int dimensions=(short)model->field14;
    native_pen_ProjectVector((const unsigned short*)context->working,(short)model->field12,(short*)projected,(short)dimensions,(const unsigned short*)model->data16,(short)model->field24);
    int coarse_count=(short)model->field122;
    for(int row=0;row<coarse_count;++row)rank_store(scores+row*2,20000);
    for(int group=0;group<(short)model->field44;++group){
        unsigned limit=rank_word(scores+(coarse_count-1)*2);
        unsigned cost=rank_distance8(projected,model->data48+group*dimensions,48,model->data100,limit);
        if(cost<limit)rank_insert_group(scores,groups,coarse_count,rank_position(scores,coarse_count,cost),cost,(unsigned)group);
    }
    int found_groups=0;
    while(found_groups<coarse_count&&rank_word(scores+found_groups*2)!=20000)++found_groups;
    int count=(short)model->field126;
    /* Fifteen scores are initialized even when the requested count is smaller. */
    for(unsigned row=0;row<15;++row)rank_store(scores+row*2,20000);
    for(int row=0;row<count;++row)rank_store(labels+row*2,65535);
    for(int group_row=0;group_row<found_groups;++group_row){
        unsigned group=rank_word(groups+group_row*2);
        unsigned begin=rank_word(model->data52+group*2),end=rank_word(model->data52+(group+1)*2);
        for(unsigned at=begin;at<end;++at){
            unsigned index=rank_word(model->data56+at*2);
            if(!((unsigned)rank_signed_word(model->data108+index*2)&model->field112))continue;
            unsigned limit=rank_word(scores+(count-1)*2);
            unsigned cost=rank_distance8(projected,model->data20+index*64u,dimensions,model->data100,limit);
            if(cost>=limit)continue;
            unsigned code=rank_word(model->data32+index*2);if(!code)continue;
            rank_insert_character(scores,labels,indices,count,rank_position(scores,count,cost),cost,code,index,1);
        }
    }
    if((short)model->field8!=0){
        const unsigned char *extra_count=(const unsigned char*)model->field64;
        const unsigned char *extra_vectors=(const unsigned char*)model->field68;
        const unsigned char *extra_labels=(const unsigned char*)model->field40;
        for(int row=0;row<(int)rank_word(extra_count);){
            unsigned limit=rank_word(scores+(count-1)*2);
            unsigned cost=rank_distance_plain(projected,extra_vectors+row*dimensions,dimensions,model->data100,limit);
            int increment=2;
            if(cost<limit){
                unsigned code=rank_word(extra_labels+row*2);
                if(code){
                    int result=rank_insert_character(scores,labels,indices,count,rank_position(scores,count,cost),cost,code,(unsigned)row,0);
                    if(result==1||result==2)increment=1;
                }
            }
            /* Native7180 and7186 are separate increments. Early duplicate
             * paths skip7180; ordinary inserted/rejected entries advance2. */
            row=(short)(row+increment);
        }
    }
    for(int row=0;row<count;++row)rank_store(indices+count*2+row*2,rank_word(labels+row*2));
    native_pen_AccumulateSort((unsigned short*)scores,output,(short)count,(const unsigned short*)indices,(const unsigned short*)model->data104);
}
