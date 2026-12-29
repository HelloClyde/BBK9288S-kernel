"""Give each oracle placement the same proven symbolic C-provider aliases."""

def selected_C_provider_symbols(spec,mapping):
    """Kernel ELF exports also contain native imports, literals and labels.

    Only actual profile providers and explicitly named CPU support/labels may
    enter a C-provider lookup. Native imports are never evidence of recovery.
    """
    names={f['name']for f in spec['functions']}
    names.update(n for f in spec['functions']for n in f.get('cpu_boundary',{}).get('labels',[]))
    names.update(row['name']for row in spec.get('cpu_support',[]))
    from typed_api_adapters import ordinary_C_support
    names.update(ordinary_C_support(spec))
    missing=sorted(names-set(mapping))
    if missing:raise ValueError('C provider namespace lacks actual symbols: '+repr(missing))
    return {name:int(mapping[name],16)if isinstance(mapping[name],str)else mapping[name]for name in sorted(names)}
def original_provider_symbols(spec):
    from typed_api_adapters import ordinary_C_support
    result={f['name']:int(f['start'],16)for f in spec['functions']}
    import iram_idle as idle
    if idle.active(spec):result[idle.NAME]=idle.VMA
    import iram_speech as speech
    if speech.active(spec):result.update({n:v[0]for n,v in speech.REGIONS.items()})
    import iram_power as power
    if power.active(spec):
        result[power.NAME]=power.VMA
        result.update({n:v[0]for n,v in power.wake.REGIONS.items()})
    for name,row in ordinary_C_support(spec).items():result[name]=result[row['owner']]
    return result

def expand_provider_aliases(spec,mapping):
    result=dict(mapping)
    from typed_api_adapters import ordinary_C_support
    providers={f['name']for f in spec['functions']}|set(ordinary_C_support(spec))
    pending={name:target for name,target in spec.get('bindings',{}).items()
        if isinstance(target,str)and not target.startswith('0x')}
    while True:
        additions={name:target for name,target in pending.items()if target in providers}
        if not additions:break
        for name,target in additions.items():
            if target not in result:raise ValueError('oracle placement lacks C provider '+target)
            address=result[target]
            if name in result and result[name]!=address:
                raise ValueError('oracle alias differs from actual C provider '+name)
            result[name]=address;providers.add(name);del pending[name]
    return result

def require_provider_namespace(spec,mapping):
    """Reject native ELF imports/literals added to a selected-provider lookup.

    Factory lookups need not contain C-only CPU labels. This checks membership;
    each consuming scope still checks its actual required targets and modules.
    """
    from typed_api_adapters import ordinary_C_support
    names={f['name']for f in spec['functions']}|set(ordinary_C_support(spec))
    names.update(r['name']for r in spec.get('cpu_support',[]))
    names.update(n for f in spec['functions']for n in f.get('cpu_boundary',{}).get('labels',[]))
    allowed=expand_provider_aliases(spec,{name:1 for name in names})
    unexpected=sorted(set(mapping)-allowed.keys())
    if unexpected:raise ValueError('provider namespace contains native imports or undeclared entries: '+repr(unexpected))
