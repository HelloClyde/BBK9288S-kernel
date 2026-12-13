/* Complete Configure10 ordinary logic. Shared source is expanded by normal C
 * inlining into every provider, with each original's independently proved data
 * locations and the tenth provider's distinct reset timing retained. */
#include "native_dictionary_configure.h"
#define DCMETHOD_FN(n) __attribute__((noinline,used,section(".c_" #n)))
#define MW(a) (*(volatile unsigned *)(a))
#define MB(a) (*(volatile unsigned char *)(a))
typedef struct {
    unsigned record_a,path,init_flag,buffer_a0,buffer_a1,buffer_b0,buffer_b1;
    unsigned reset_before_all_subsources;
} configure_locations;

static __attribute__((always_inline)) inline void copy_record_tables(unsigned record,unsigned first,unsigned second)
{
    volatile native_dictionary_source_record *r=(volatile native_dictionary_source_record *)record;
    /* LD.H counts are signed16, then SLL32 by1. Negative lengths are not
     * repaired or silently reinterpreted as positive unsigned16 lengths. */
    unsigned bytes=(unsigned)(int)(short)r->count_a_raw<<1;
    unsigned input=r->table_a;
    (void)native_runtime_memcpy(first,input,bytes);
    bytes=(unsigned)(int)(short)r->count_b_raw<<1;
    input=r->table_b;
    (void)native_runtime_memcpy(second,input,bytes);
    r->table_a=first;
    r->table_b=second;
}

static __attribute__((always_inline)) inline void configure_builtin(unsigned raw_subsource,unsigned char *status,configure_locations p)
{
    unsigned subsource=(unsigned char)raw_subsource;
    native_dictionary_source_record local; /* Original uncached40B is uninitialized. */
    unsigned result;
    if(MB(0x23874a8u)){
        if(!MB(p.init_flag)){
            MW(p.record_a+36u)=0;
            MB(p.init_flag)=1;
        }
        unsigned capacity=MW(p.record_a+36u);
        if(capacity){
            result=(short)native_dictionary_ActivateBufferedSource((const native_dictionary_source_record *)p.record_a,capacity)!=0;
        }else{
            if(!(unsigned char)native_dictionary_LoadConfiguration((const char *)p.path,(native_dictionary_source_record *)p.record_a,subsource)){
                *(volatile unsigned char *)status=0;return;
            }
            copy_record_tables(p.record_a,p.buffer_a0,p.buffer_a1);
            capacity=MW(p.record_a+36u);
            result=(short)native_dictionary_ActivateBufferedSource((const native_dictionary_source_record *)p.record_a,capacity)!=0;
        }
    }else{
        /* Provider9 does this before the subsource branch. Other9 do it only
         * for subsource0. This is an original difference, not a shared default. */
        if(p.reset_before_all_subsources||subsource==0){
            if(MB(0x2386930u))MW(p.record_a+24u)=0;
        }
        if(subsource==0){
            if(MW(p.record_a+24u)){
                result=(short)native_dictionary_ActivateSource((const native_dictionary_source_record *)p.record_a)!=0;
            }else{
                if(!(unsigned char)native_dictionary_LoadConfiguration((const char *)p.path,(native_dictionary_source_record *)p.record_a,subsource)){
                    *(volatile unsigned char *)status=0;return;
                }
                copy_record_tables(p.record_a,p.buffer_a0,p.buffer_a1);
                result=(short)native_dictionary_ActivateSource((const native_dictionary_source_record *)p.record_a)!=0;
            }
        }else if(subsource==1){
            unsigned record_b=p.record_a+40u;
            if(MW(record_b+24u)){
                result=(short)native_dictionary_ActivateSource((const native_dictionary_source_record *)record_b)!=0;
            }else{
                if(!(unsigned char)native_dictionary_LoadConfiguration((const char *)p.path,(native_dictionary_source_record *)record_b,subsource)){
                    *(volatile unsigned char *)status=0;return;
                }
                copy_record_tables(record_b,p.buffer_b0,p.buffer_b1);
                result=(short)native_dictionary_ActivateSource((const native_dictionary_source_record *)record_b)!=0;
            }
        }else{
            if(!(unsigned char)native_dictionary_LoadConfiguration((const char *)p.path,&local,subsource)){
                *(volatile unsigned char *)status=0;return;
            }
            result=(short)native_dictionary_ActivateSource(&local)!=0;
        }
    }
    *(volatile unsigned char *)status=(unsigned char)result;
}

#define DEFINE_CONFIGURE(n,record,path,flag,a0,a1,b0,b1,reset) \
DCMETHOD_FN(native_dictionary_ConfigureBuiltin##n) \
void native_dictionary_ConfigureBuiltin##n(unsigned raw_subsource,unsigned char *status) \
{configure_builtin(raw_subsource,status,(configure_locations){record,path,flag,a0,a1,b0,b1,reset});}
DEFINE_CONFIGURE(0,0x2389ee4u,0x2206bd8u,0x238aed8u,0x2389f34u,0x238a31cu,0x238a704u,0x238aaecu,0)
DEFINE_CONFIGURE(1,0x238f888u,0x22340a0u,0x239087cu,0x238f8d8u,0x238fcc0u,0x23900a8u,0x2390490u,0)
DEFINE_CONFIGURE(2,0x238aee4u,0x2206c8cu,0x238bed8u,0x238af34u,0x238b31cu,0x238b704u,0x238baecu,0)
DEFINE_CONFIGURE(3,0x238deccu,0x2206cecu,0x238eec0u,0x238df1cu,0x238e304u,0x238e6ecu,0x238ead4u,0)
DEFINE_CONFIGURE(4,0x238ced4u,0x2206cccu,0x238dec8u,0x238cf24u,0x238d30cu,0x238d6f4u,0x238dadcu,0)
DEFINE_CONFIGURE(5,0x23808fcu,0x21e8f68u,0x23818f0u,0x238094cu,0x2380d34u,0x238111cu,0x2381504u,0)
DEFINE_CONFIGURE(6,0x2387ef4u,0x2206b98u,0x2388ee8u,0x2387f44u,0x238832cu,0x2388714u,0x2388afcu,0)
DEFINE_CONFIGURE(7,0x238bedcu,0x2206cacu,0x238ced0u,0x238bf2cu,0x238c314u,0x238c6fcu,0x238cae4u,0)
DEFINE_CONFIGURE(8,0x2388eecu,0x2206bb8u,0x2389ee0u,0x2388f3cu,0x2389324u,0x238970cu,0x2389af4u,0)
DEFINE_CONFIGURE(9,0x2390880u,0x22340c0u,0x2391874u,0x23908d0u,0x2390cb8u,0x23910a0u,0x2391488u,1)
#undef DEFINE_CONFIGURE

