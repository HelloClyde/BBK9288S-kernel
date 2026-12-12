/* Test task only: real create/start/dispatch/ext_tsk, no normal return. */
extern void probe_ext_tsk(void);
extern volatile unsigned probe_task_state[3];
__attribute__((used,noinline,noreturn,section(".probe_return")))
void probe_task_returned(void)
{
    probe_task_state[1]=1;
    for(;;){}
}
__attribute__((used,noinline,section(".probe")))
void probe_task_entry(int start_code)
{
    ++probe_task_state[0];
    probe_task_state[2]=(unsigned)start_code;
    probe_ext_tsk();
    probe_task_returned();
}
