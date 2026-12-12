/* Test-only alarm callback. Selected ROS task service, terminal ret_tmr. */
extern int probe_release_task(int);
extern volatile unsigned probe_wake_state[3]; /* target ID, result, count */
__attribute__((used,noinline,section(".probe_body")))
void wakeup_callback_body(void)
{
    probe_wake_state[1]=probe_release_task(probe_wake_state[0]);
    ++probe_wake_state[2];
}
__attribute__((naked,section(".probe"))) void wakeup_callback_probe(void)
{
    __asm__ volatile("call wakeup_callback_body\ncall probe_ret_tmr\n");
}
