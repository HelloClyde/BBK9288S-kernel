/* Test callback only. Entered by real RETI; records its ABI, calls ret_tmr. */
__attribute__((naked,section(".probe"))) void irq_callback_probe(void)
{
    __asm__ volatile("ext 78\next 4320\nld.w %r4, 0\n" /* 02743800 */
      "ld.w [%r4], %r0\next 4\nld.w [%r4], %r1\next 8\nld.w [%r4], %r2\n"
      "ext 12\nld.w [%r4], %r3\nld.w %r5, %sp\next 16\nld.w [%r4], %r5\n"
      "ext 20\nld.w %r5, [%r4]\nadd %r5, 1\next 20\nld.w [%r4], %r5\n"
      "call probe_ret_tmr\n");
}
