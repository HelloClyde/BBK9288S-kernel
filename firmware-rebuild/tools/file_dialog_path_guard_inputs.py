"""Caller-owned path guard tails, initialized before any subject invocation."""
from file_dialog_layout import STATE_BASE
P=STATE_BASE
NODE=0x27d0000
PREFIX=1024
MAX_COMPARED=65538+1024

def initialize_long_path_guard_tails(remote,compared):
    if type(compared)is not int or not PREFIX<=compared<=MAX_COMPARED:
        raise ValueError('FileDialog compared path capacity outside the owned fixture')
    if compared==PREFIX:return
    tail=bytes(compared-PREFIX)
    remote.write(P+PREFIX,tail)
    remote.write(NODE+PREFIX,tail)
