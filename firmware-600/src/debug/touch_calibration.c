/* SPDX-License-Identifier: GPL-3.0-only */
/* GUI-only persistence of the native three raw calibration points.
 * Two CRC-protected slots keep the previous record during a new write.
 * Restore always uses the original native calibration validator/calculator.
 */
typedef unsigned U;
typedef unsigned short H;
typedef unsigned char B;
typedef U (*F)(U,U,U,U);
#define W(a) (*(volatile U *)(a))
#define R8(a) (*(volatile B *)(a))
#define FN(a) ((F)(a))
#define MAGIC 0x354c4354u
extern U fs_0(U,U,U,U),fs_1(U,U,U,U),fs_2(U,U,U,U),fs_3(U,U,U,U),fs_7(U,U,U,U),fs_22(U,U,U,U);
extern int d88_file_native_available(void);
struct Record {U magic,version,model,generation,geometry;H points[6];U crc;};
_Static_assert(sizeof(struct Record)==36,"calibration record ABI");
/* version, last error, loaded slot+1, saved slot+1, successful saves */
volatile U calibration_diagnostic[11]={1,0,0,0,0,0,0,0,0,0,0};
static const char paths[2][16]={"A:\\9288CAL0.DAT","A:\\9288CAL1.DAT"};
static U psr(void) {U n;__asm__ volatile("ld.w %0, %%psr":"=r"(n)::"memory");return n;}
static int ready(void) {
    U base=W(0x022523f8),status=psr();
    calibration_diagnostic[5]=status;calibration_diagnostic[6]=W(0x02319df8);calibration_diagnostic[7]=base;
    calibration_diagnostic[8]=R8(0x02319e00)|(R8(0x02319e01)<<8)|(W(0x02308c08)<<16)|(R8(0x0238086c)<<24);
    if((status&0x710)!=0x10 || R8(0x02319e00)||(R8(0x02319e01)&7) ||
       base<0x02000000 || base>0x02800000-9*72 || (base&3) || W(0x02319df8)!=base+72 ||
       W(0x02308c08) || R8(0x0238086c))return 0;
    if(!d88_file_native_available()) {calibration_diagnostic[8]|=0x20000000;return 0;}
    if(!W(0x02391888)) {
        U result=fs_22(0,0,0,0);
        calibration_diagnostic[9]=result;calibration_diagnostic[10]=W(0x02308aa0);
        if((int)result<0 || !W(0x02391888)) {calibration_diagnostic[8]|=0x40000000;return 0;}
    }
    return 1;
}
static U model(void) {return W(0x02415000+668);}
static U geometry(void) {return W(0x023806d4)|(W(0x023806d8)<<16);}
static U crc(const void *data,U n) {
    const B *p=data;U c=~0u,i;
    while(n--) {c^=*p++;for(i=0;i<8;i++)c=(c>>1)^(0xedb88320u&(0u-(c&1)));}
    return ~c;
}
static int valid(const struct Record *r) {
    return r->magic==MAGIC && r->version==1 && r->model==model() &&
           r->generation && r->geometry==geometry() && r->crc==crc(r,32);
}
static int read_slot(U slot,struct Record *r) {
    U handle=fs_0((U)paths[slot],(U)"rb",0,0),n,extra;B byte;
    int closed,error;
    if(!handle)return W(0x02308aa0)==0x12?0:-1;
    n=fs_2((U)r,1,sizeof(*r),handle);extra=fs_2((U)&byte,1,1,handle);
    error=(int)fs_7(handle,0,0,0);
    closed=(int)fs_1(handle,0,0,0);
    if(error||closed)return -1;
    return n==sizeof(*r) && extra==0 && valid(r);
}
static int newer(U a,U b) {return (int)(a-b)>0;}
static int equal(const struct Record *a,const struct Record *b) {
    U i;for(i=0;i<sizeof(*a);i++)if(((const B*)a)[i]!=((const B*)b)[i])return 0;
    return 1;
}
static int apply(const struct Record *r) {return FN(0x02008bb4)((U)r->points,0,0,0)!=0;}
int calibration_load(void) {
    struct Record records[2];int ok0,ok1,first;
    if(!ready()) {calibration_diagnostic[1]=1;return 0;}
    ok0=read_slot(0,&records[0]);ok1=read_slot(1,&records[1]);
    if(ok0<0)ok0=0;if(ok1<0)ok1=0;
    if(!ok0&&!ok1) {calibration_diagnostic[1]=2;return 0;}
    first=ok1&&(!ok0||newer(records[1].generation,records[0].generation));
    if(!apply(&records[first])) {
        first^=1;
        if(!(first?ok1:ok0)||!apply(&records[first])) {calibration_diagnostic[1]=3;return 0;}
    }
    calibration_diagnostic[1]=0;calibration_diagnostic[2]=(U)first+1;
    return 1;
}
int calibration_save(U points) {
    struct Record records[2],record,check;int ok0,ok1,latest,slot;U i,handle,n;int closed;
    if(!ready()) {calibration_diagnostic[1]=1;return 0;}
    ok0=read_slot(0,&records[0]);ok1=read_slot(1,&records[1]);
    if(ok0<0||ok1<0) {calibration_diagnostic[1]=6;return 0;}
    latest=ok1&&(!ok0||newer(records[1].generation,records[0].generation));
    record.magic=MAGIC;record.version=1;record.model=model();record.geometry=geometry();
    record.generation=(ok0||ok1)?records[latest].generation+1:1;
    if(!record.generation)record.generation=1;
    for(i=0;i<6;i++)record.points[i]=((const H*)points)[i];
    /* Repeated native validation of the same points must not wear the disk. */
    if(ok0||ok1) {
        for(i=0;i<6;i++)if(record.points[i]!=records[latest].points[i])break;
        if(i==6) {calibration_diagnostic[1]=0;return 1;}
    }
    record.crc=crc(&record,32);slot=(ok0||ok1)?latest^1:0;
    handle=fs_0((U)paths[slot],(U)"wb",0,0);
    if(!handle) {calibration_diagnostic[1]=4;return 0;}
    n=fs_3((U)&record,1,sizeof(record),handle);closed=(int)fs_1(handle,0,0,0);
    if(n!=sizeof(record)||closed||read_slot((U)slot,&check)!=1||!equal(&check,&record)) {
        calibration_diagnostic[1]=5;return 0;
    }
    calibration_diagnostic[1]=0;calibration_diagnostic[3]=(U)slot+1;calibration_diagnostic[4]++;
    return 1;
}
/* Only the startup calibration call is allowed to skip its native dialog. */
extern int runtime_settings_load(void);
extern void boot_media_start(void);
U calibration_boot(U a,U b,U c,U d) {
    U result;
    result=calibration_load()?1:FN(0x02008950)(a,b,c,d);
    /* Optional media must not add another filesystem initialization attempt
     * to a startup whose native calibration/storage recovery already failed. */
    if(result==1&&W(0x02391888)) {
        (void)runtime_settings_load();
        boot_media_start();
    }
    return result;
}
/* Both startup and the settings dialog call this after collecting points.
 * A storage failure must not invalidate an otherwise successful calibration.
 */
U calibration_commit(U points,U b,U c,U d) {
    U result=FN(0x02008bb4)(points,b,c,d);
    if(result)(void)calibration_save(points);
    return result;
}
