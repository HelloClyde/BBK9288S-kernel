/* Test-only media-management contract, not NAND implementation. */
typedef unsigned u32;
typedef int (*progress_fn)(int);
#define P ((volatile u32*)0x27c4000)
#define W(a) (*(volatile u32*)(a))
#define FN(n) __attribute__((used,noinline,section(".fixture_" #n)))
FN(volume_probe_init)
int volume_probe_init(void){++P[4];return (int)P[0];}
FN(volume_probe_format)
int volume_probe_format(progress_fn callback)
{
    ++P[5];P[6]=(u32)callback;
    if(callback && P[2]){callback(0);callback(50);}
    return (int)P[1];
}
FN(volume_probe_progress)
int volume_probe_progress(int percent)
{
    unsigned i=P[7]++;
    if(i<16){
        P[16+4*i]=(u32)percent;P[17+4*i]=W(0x2308be8);
        P[18+4*i]=W(0x2308a94);P[19+4*i]=W(0x2391888);
    }
    if(percent==100 && P[8])W(0x2308aa0)=P[8];
    return (int)P[3];
}
