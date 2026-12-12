/* Diagnostic only. Do not link this probe into the firmware. */
unsigned c33_clear_mask_probe(unsigned index)
{
    return ~(1u<<(index&31));
}
