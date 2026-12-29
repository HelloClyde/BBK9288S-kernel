"""Prove ROS calls in displaced filesystem routines against the linked C callers."""
import collections,hashlib
def _auxiliary_calls(original,candidate,receipt,symbols,functions,intervals,built,references):
    if 'auxiliary_C_text' not in receipt:return {}
    from reclaimed_aux import START,END,BEFORE,EXTENT
    base=0x2000000
    info=receipt['auxiliary_C_text']
    assert (int(info['start'],16),int(info['end_exclusive'],16))==(START,END)
    assert hashlib.sha256(original[START-base:END-base]).hexdigest()==BEFORE
    n=info['bytes']
    block=candidate[START-base:END-base]
    assert 80<n<=EXTENT and not any(block[n:]) and hashlib.sha256(block[:n]).hexdigest()==info['sha256']
    callers={at:f for at,f in functions.items()if START<=at<END}
    assert len(callers)==59 and {f['name'] for f in callers.values()}==set(info['superseded'])
    ros={int(f['start'],16):f['name']for f in intervals}
    destinations={symbols[name]:name for name in ros.values()}
    assert len(destinations)==len(ros)
    prior=collections.defaultdict(list)
    for ref in references:
        at=int(ref['address'],16)
        if not START<=at<END:continue
        assert ref['kind']=='call'
        source,=[f['name']for p,f in callers.items()if p<=at<int(f['end'],16)]
        dest=ros[int(ref['target'],16)]
        assert source.startswith('native_fs_') and dest in ('native_ros_twai_sem','native_ros_sig_sem')
        prior[source,dest].append(at)
    assert len(prior)==28 and sum(map(len,prior.values()))==33
    now=collections.defaultdict(list)
    for source in sorted({k[0] for k in prior}):
        entry=symbols[source]
        assert 0x2396000<=entry<0x2400000
        for target,edges in built.trace(entry)['calls'].items():
            assert target not in ros
            if target not in destinations:continue
            for edge in edges:
                site=int(edge['address'],16)
                ins=built.decode(site)
                assert edge['resolution']=='encoded_relative' and ins.base=='call' and ins.relative and ins.target==target
                now[source,destinations[target]].append(site)
    assert {k:len(v)for k,v in prior.items()}=={k:len(v)for k,v in now.items()}
    # Match sites by owner, destination and multiplicity. Ordering is only
    # for reporting, not a claim of source-line or execution-order identity.
    result={old:(new,k[0])for k in prior for old,new in zip(sorted(prior[k]),sorted(now[k]))}
    assert len(result)==len({x[0]for x in result.values()})==33
    return result

def moved_calls(original,candidate,receipt,symbols,functions,intervals,built,references,kernel):
    """Match both displaced FS ranges without masking references outside either."""
    if not __debug__:raise ValueError('ROS coverage requires Python assertions')
    from fs_core_map import START,STOP,ENTRIES,PROVIDERS,ORIGINAL,ASSEMBLY
    import low_provider
    base=0x2000000
    result=_auxiliary_calls(original,candidate,receipt,symbols,functions,intervals,built,references)
    assert len(result)==33
    info=receipt['retired_FS_cache']
    assert (int(info['start'],16),int(info['end'],16),info['bytes'])==(START,STOP,STOP-START)
    assert hashlib.sha256(original[START-base:STOP-base]).hexdigest()==ORIGINAL
    assert info['removed_assembly']==ASSEMBLY and info['verified_live_edges']==56
    assert tuple(sorted((p,f['name'])for p,f in functions.items()if START<=p<STOP))==ENTRIES
    assert info['providers']=={n:hex(symbols[n])for p,n in ENTRIES}
    assert len(ENTRIES)==18 and len(PROVIDERS)==17
    ros={int(f['start'],16):f['name']for f in intervals}
    targets={symbols[name]:name for name in ros.values()}
    assert len(targets)==len(ros)
    prior={}
    for row in references:
        at=int(row['address'],16)
        if not START<=at<STOP:continue
        assert row['kind']=='call'
        caller,=[n for p,n in ENTRIES if p<=at<int(functions[p]['end'],16)]
        pair=caller,ros[int(row['target'],16)]
        assert pair not in prior
        prior[pair]=at
    expected={'native_fs_flush_cache':(0x207cfe0,0x207d028),
              'native_fs_read_cluster':(0x207dbee,0x207dc10),
              'native_fs_access':(0x207ded0,0x207dee4)}
    assert prior=={(n,target):a for n,sites in expected.items()
                   for target,a in zip(('native_ros_twai_sem','native_ros_sig_sem'),sites)}
    now={};cursor=START;total=0
    # Inspect all eighteen replacements, even callers with no factory ROS edges.
    for p,name in ENTRIES:
        start=symbols[name]
        if name in PROVIDERS:
            assert cursor<=start<STOP and not any(candidate[cursor-base:start-base])
            limit=STOP
        else:
            assert name=='native_fs_packed_time' and 0x2396000<=start<0x2400000
            limit=0x2400000
        code=low_provider.code(kernel.parent/'system-C.elf',name,start,limit)
        assert code==low_provider.code(kernel.parent/'C/C-probe.elf',name,start,limit)
        assert code==candidate[start-base:start-base+len(code)]
        if name in PROVIDERS:
            cursor=start+len(code);total+=len(code)
        for target,edges in built.trace(start)['calls'].items():
            assert not 0x209252a<=target<0x2095212
            if target not in targets:continue
            pair=name,targets[target]
            for edge in edges:
                site=int(edge['address'],16);ins=built.decode(site)
                assert start<=site<ins.end<=start+len(code)
                assert edge['resolution']=='encoded_relative' and ins.base=='call' and ins.relative and ins.target==target
                assert pair not in now and pair in prior
                now[pair]=site
    assert cursor<=STOP and not any(candidate[cursor-base:STOP-base])
    assert total==info['executable_C_bytes'] and STOP-cursor==info['trailing_zero_bytes']
    assert set(prior)==set(now) and len(now)==6 and not set(result).intersection(prior.values())
    result.update({old:(now[key],key[0])for key,old in prior.items()})
    assert len(result)==len({new for new,name in result.values()})==39
    return result
