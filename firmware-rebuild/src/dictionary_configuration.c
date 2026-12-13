/* Full original shared configuration/source suppliers. No format inference,
 * default success, old-body call or added cleanup is introduced. */
#include "native_dictionary_configure.h"
#define DCONFIG_FN(n) __attribute__((noinline,used,section(".c_" #n)))
#define CW(a) (*(volatile unsigned *)(a))
#define CB(a) (*(volatile unsigned char *)(a))

DCONFIG_FN(native_dictionary_LoadConfiguration)
unsigned native_dictionary_LoadConfiguration(const char *name,native_dictionary_source_record *record,unsigned raw_subsource)
{
    unsigned subsource=(unsigned char)raw_subsource;
    volatile native_dictionary_source_record *out=record;
    struct {unsigned first,middle,last;unsigned short count,opaque14;} volatile local;
    local.last=0;local.middle=0;local.first=0;
    if(native_runtime_strcmp(0x238694cu,(unsigned)name)!=0){
        (void)native_runtime_strcpy(0x238694cu,(unsigned)name);
        unsigned old=CW(0x2386b54u);
        if(old){(void)native_fs_fclose((struct u_FAT_FILE *)old);CW(0x2386b54u)=0;}
        unsigned opened=(unsigned)native_fs_fopen(name,(const char *)0x2205334u);
        CW(0x2386b54u)=opened;
        if(!opened)return 0;
        if(!CW(0x2386944u))CW(0x2386944u)=native_runtime_malloc(1024);
        if(!CW(0x2386948u)){
            unsigned second=native_runtime_malloc(1024);
            CW(0x2386948u)=second;
            if(!second&&!CW(0x2386944u)){
                (void)native_gui_MessageBox(0,(const signed char *)0x2205338u,(const signed char *)0x2205348u,0);
                (void)native_fs_fclose((struct u_FAT_FILE *)CW(0x2386b54u));
                return 0;
            }
        }
        (void)native_runtime_memset(CW(0x2386944u),0,1024);
        (void)native_runtime_memset(CW(0x2386948u),0,1024);
        (void)native_fs_fread((void *)0x22e30ccu,128,1,(struct u_FAT_FILE *)CW(0x2386b54u));
        (void)native_fs_fread((void *)0x22e314cu,128,1,(struct u_FAT_FILE *)CW(0x2386b54u));
    }else{
        (void)native_runtime_memset(CW(0x2386944u),0,1024);
        (void)native_runtime_memset(CW(0x2386948u),0,1024);
    }
    if(subsource>13){
        (void)native_fs_fclose((struct u_FAT_FILE *)CW(0x2386b54u));
        return 0;
    }
    /* Exact file-header word addresses proved separately for all14 cases.
     * This is data, not a native jump table or an instruction interpreter. */
    static const unsigned section_word[14]={
        0x22e3168u,0x22e3170u,0x22e316cu,0x22e3174u,0x22e317cu,
        0x22e3180u,0x22e3184u,0x22e3188u,0x22e318cu,0x22e319cu,
        0x22e31a0u,0x22e31a4u,0x22e3194u,0x22e3198u};
    unsigned field=section_word[subsource];
    struct u_FAT_FILE *file=(struct u_FAT_FILE *)CW(0x2386b54u);
    unsigned position=CW(field);
    (void)native_fs_fseek(file,(long)position,0);
    (void)native_fs_fread((void *)&local.first,4,1,(struct u_FAT_FILE *)CW(0x2386b54u));
    (void)native_fs_fread((void *)&local.middle,4,1,(struct u_FAT_FILE *)CW(0x2386b54u));
    (void)native_fs_fread((void *)&local.last,4,1,(struct u_FAT_FILE *)CW(0x2386b54u));
    position=CW(field);position+=local.first;
    file=(struct u_FAT_FILE *)CW(0x2386b54u);
    (void)native_fs_fseek(file,(long)position,0);
    /* Count is intentionally uninitialized until this actual2B read. */
    (void)native_fs_fread((void *)&local.count,2,1,(struct u_FAT_FILE *)CW(0x2386b54u));
    unsigned bytes=(unsigned)local.count*2u;
    unsigned destination=CW(0x2386944u);
    file=(struct u_FAT_FILE *)CW(0x2386b54u);
    (void)native_fs_fread((void *)destination,bytes,1,file);
    bytes=(unsigned)local.count*2u;
    destination=CW(0x2386948u);
    file=(struct u_FAT_FILE *)CW(0x2386b54u);
    (void)native_fs_fread((void *)destination,bytes,1,file);
    unsigned base=CW(field);
    unsigned middle=local.middle;
    out->word0=base+middle;
    base=CW(field);
    unsigned last=local.last;
    out->word4=base+last;
    if(subsource==0){
        out->word32=0;
        unsigned used=middle+12u+CW(field)-local.first;
        out->word36=CW(0x22e316cu)-used;
    }
    out->word32=0;
    unsigned count=local.count;
    out->count_a_raw=(unsigned short)count;
    out->table_a=CW(0x2386944u);
    out->count_b_raw=(unsigned short)count;
    out->table_b=CW(0x2386948u);
    out->word24=CW(0x22e3158u);
    out->file_name=name;
    return 1;
}

static __attribute__((always_inline)) inline void publish_source(const native_dictionary_source_record *record)
{
    const volatile native_dictionary_source_record *source=record;
    CW(0x22e4430u)=source->word0;
    CW(0x22e4438u)=source->word4;
    CW(0x22e4428u)=source->table_a;
    CW(0x22e442cu)=source->table_b;
    CW(0x22e443cu)=source->word24;
    CW(0x22e4434u)=0;
    CW(0x22e37d4u)=source->word32;
    CB(0x2386b68u)=0;
    CW(0x22e441cu)=0;
}

DCONFIG_FN(native_dictionary_ActivateSource)
int native_dictionary_ActivateSource(const native_dictionary_source_record *record)
{
    const volatile native_dictionary_source_record *source=record;
    publish_source(record);
    if(*(const volatile signed char *)source->file_name==0)return 0;
    if(native_runtime_strcmp(0x2386b6cu,(unsigned)source->file_name)==0){
        if(CW(0x2386b64u))return 1;
    }else{
        unsigned old=CW(0x2386b64u);
        if(old){(void)native_fs_fclose((struct u_FAT_FILE *)old);CW(0x2386b64u)=0;}
    }
    unsigned opened=(unsigned)native_fs_fopen(source->file_name,(const char *)0x22053b8u);
    CW(0x2386b64u)=opened;
    if(!opened)return 0;
    (void)native_runtime_strcpy(0x2386b6cu,(unsigned)source->file_name);
    (void)native_fs_fseek((struct u_FAT_FILE *)CW(0x2386b64u),0,2);
    CW(0x22e4440u)=(unsigned)native_fs_ftell((struct u_FAT_FILE *)CW(0x2386b64u));
    return 1;
}

DCONFIG_FN(native_dictionary_ActivateBufferedSource)
int native_dictionary_ActivateBufferedSource(const native_dictionary_source_record *record,unsigned raw_capacity)
{
    const volatile native_dictionary_source_record *source=record;
    publish_source(record);
    CW(0x22e31e0u)=0xffffffffu;
    if(*(const volatile signed char *)source->file_name==0)return 0;
    if(native_runtime_strcmp(0x2386b6cu,(unsigned)source->file_name)!=0){
        unsigned old=CW(0x2386b64u);
        if(old){(void)native_fs_fclose((struct u_FAT_FILE *)old);CW(0x2386b64u)=0;}
    }
    if(!CW(0x2386b64u)){
        unsigned file=(unsigned)native_fs_fopen(source->file_name,(const char *)0x22053b8u);
        CW(0x2386b64u)=file;
        if(!file){(void)native_dictionary_ErrorMessage((const char *)0x22053f0u);return 0;}
        (void)native_runtime_strcpy(0x2386b6cu,(unsigned)source->file_name);
        (void)native_fs_fseek((struct u_FAT_FILE *)CW(0x2386b64u),0,2);
        CW(0x22e4440u)=(unsigned)native_fs_ftell((struct u_FAT_FILE *)CW(0x2386b64u));
    }
    unsigned fill=CW(0x22e4394u);
    if(fill)return 1;
    char message[200];
    (void)native_runtime_memset((unsigned)message,fill,200);
    unsigned capacity=raw_capacity;
    if(capacity==0)capacity=0x2800u; /* Exact original default, not a repair. */
    unsigned allocation=native_runtime_malloc(capacity);
    CW(0x22e4394u)=allocation;
    if(!allocation){
        (void)native_runtime_memset((unsigned)message,allocation,200);
        (void)native_runtime_sprintf(message,(const char *)0x2205410u,capacity);
        (void)native_gui_MessageBox((int)allocation,(const signed char *)message,(const signed char *)0x22053e4u,allocation);
        /* Original continues with null destination. Unsafe OPEN runtime domain. */
    }
    unsigned position=CW(0x22e4430u);
    unsigned chunks=native_runtime_map_divide(capacity,0x5000u);
    unsigned destination=CW(0x22e4394u);
    for(unsigned index=0;(int)index<(int)chunks;++index){
        (void)native_fs_abs_read((void *)destination,position,0x5000u,(struct u_FAT_FILE *)CW(0x2386b64u));
        position+=0x5000u;destination+=0x5000u;
    }
    unsigned consumed=chunks*0x5000u;
    (void)native_fs_abs_read((void *)destination,position,capacity-consumed,(struct u_FAT_FILE *)CW(0x2386b64u));
    return 1;
}
