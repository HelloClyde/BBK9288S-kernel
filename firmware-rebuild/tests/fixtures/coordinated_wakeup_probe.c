/* Test-only coordination: arm an actual alarm and wait in one GUI call. */
typedef unsigned u32;
typedef unsigned short u16;
typedef unsigned char u8;
typedef struct {u16 epoch,padding;u32 tick;} Time;
extern int probe_def_alm(int,u32,unsigned,volatile Time*);
extern int probe_tslp_tsk(int);
extern int probe_wup_tsk(int);
extern int probe_rel_wai(int);
extern int probe_twai_sem(int,int);
extern void probe_ret_tmr(void);
extern volatile u32 probe_state[];
extern volatile u32 probe_tick,probe_current,probe_task_base;
#define W(a) (*(volatile u32*)(a))
#define H(a) (*(volatile u16*)(a))
#define B(a) (*(volatile u8*)(a))
__attribute__((naked,section(".probe_callback"))) void coordinated_wake_callback(void);
__attribute__((used,noinline,section(".probe_body")))
void coordinated_wake_body(void)
{
    u32 target=probe_state[4],current=probe_current;
    u32 state=W(target+60),flags=H(target+64),phase=probe_state[3],tick=probe_tick;
    u32 mode=probe_state[24],wait_mask=mode?0x20:1;
    ++probe_state[18];probe_state[20]=tick;probe_state[21]=current;probe_state[22]=state;probe_state[23]=flags;
    u32 event=probe_state[26]++;volatile u32 *log=probe_state+28+8*(event<8?event:7);
    log[0]=tick;log[1]=current;log[2]=state;log[3]=flags;log[4]=phase;
    if(current!=target && (state&0x04000000) && (flags&wait_mask)) {
        log[5]=1;int result=mode?probe_rel_wai((int)probe_state[0]):probe_wup_tsk((int)probe_state[0]);
        probe_state[1]=(u32)result;log[6]=(u32)result;
        if(!result)++probe_state[2];
    }else if(current==target && !(state&0x04000000) && !(flags&wait_mask) && (phase==1||phase==2)) {
        /* Strict pre-wait race only. Alternate an unused real alarm node:
         * ret_tmr must still finish/remove the currently executing node. */
        ++probe_state[19];log[5]=2;
        if(probe_state[19]<=8){
            u32 next=probe_state[8]==probe_state[6]?probe_state[7]:probe_state[6];
            probe_state[8]=next;Time time={0,0,2};
            int result=probe_def_alm((int)next,(u32)coordinated_wake_callback,1,&time);
            probe_state[25]=(u32)result;log[6]=(u32)result;
        }else{probe_state[25]=0xfffffff0;log[6]=0xfffffff0;}
    }else{log[5]=3;log[6]=0xffffffef;probe_state[1]=0xffffffef;}
    log[7]=probe_tick;
}
__attribute__((naked,section(".probe_callback")))
void coordinated_wake_callback(void)
{
    __asm__ volatile("call coordinated_wake_body\ncall probe_ret_tmr\n");
}
__attribute__((used,noinline,section(".probe_call")))
int coordinated_arm_and_sleep(unsigned task_id,unsigned timeout,unsigned slot,unsigned spare)
{
    probe_state[0]=task_id;probe_state[1]=0xdeadbeef;probe_state[2]=0;probe_state[3]=1;
    u32 target=probe_task_base+72*task_id;probe_state[4]=target;probe_state[5]=timeout;
    probe_state[6]=slot;probe_state[7]=spare;probe_state[8]=slot;
    probe_state[9]=probe_tick;Time time={0,0,2};
    int armed=probe_def_alm((int)slot,(u32)coordinated_wake_callback,1,&time);
    probe_state[15]=(u32)armed;probe_state[10]=probe_tick;
    if(armed){probe_state[3]=3;return armed;}
    probe_state[3]=2;
    /* Optional diagnostic-only race injection. Normal cases use zero.
     * Waiting three actual ticks while still current deliberately exercises
     * the strict early-callback rearm branch, not the normal coordination. */
    if(probe_state[27])while((u32)(probe_tick-probe_state[10])<probe_state[27]){}
    probe_state[11]=probe_tick;probe_state[12]=probe_current;
    probe_state[13]=W(target+60);probe_state[14]=H(target+64);
    int result=probe_state[24]?probe_twai_sem(8,(int)timeout):probe_tslp_tsk((int)timeout);
    probe_state[16]=(u32)result;probe_state[17]=probe_tick;probe_state[3]=3;
    return result;
}
