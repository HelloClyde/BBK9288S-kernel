"""Distinguish native RTC CALL bridges from already linked ordinary C drivers."""
GET='native_rtc_GetCurrDateTime';SET='native_rtc_SetCurrDateTime';WORDS='native_rtc_read_calendar_words'
def C_RTC_provider_targets(lookup):
    present=[GET in row for row in lookup]
    if not any(present):return None
    if len(lookup)!=3 or not all(present):raise ValueError('partial recovered RTC namespace')
    if lookup[0].get(GET)!=0x2004f34 or lookup[0].get(SET)!=0x2004ec0:
        raise ValueError('RTC factory ABI endpoints differ from fixed SDK input')
    legacy=['native_rtc_read_calendar' in row for row in lookup]
    if any(legacy) and not all(legacy):raise ValueError('partial legacy RTC alias namespace')
    if lookup[0].get(WORDS)!=lookup[0][GET]:raise ValueError('RTC adapter must project the original getter')
    records=[]
    for index,row in enumerate(lookup):
        if WORDS not in row or SET not in row:
            raise ValueError('recovered RTC lacks its typed FS word adapter or setter')
        if legacy[index] and row['native_rtc_read_calendar']!=row[WORDS]:raise ValueError('FS RTC alias bypasses its ordinary word adapter')
        if index:
            if row[GET]==lookup[0][GET]or row[SET]==lookup[0][SET]or row[WORDS]==lookup[0][WORDS]:raise ValueError('recovered RTC endpoint still uses stock code')
            if row[GET]==row[WORDS]:raise ValueError('typed RTC and word-argument source contracts require distinct C definitions')
            records.append({'guest':index,'kind':'real_C_RTC_driver','RTC_provider':hex(row[GET]),
              'ordinary_FS_word_adapter':hex(row[WORDS]),'old_RTC_body':hex(lookup[0][GET]),'native_instruction_patches':0})
    return records
def RTC_backend_scope(lookup):
    restored=C_RTC_provider_targets(lookup)is not None
    return {'RTC_backend':'real_C_driver_via_ordinary_FS_word_adapter'if restored else'original_RTC_with_exact_C_provider_CALL_bridges',
      'native_RTC_CALL_bridge_used':not restored,'old_recovered_RTC_bodies_are_guarded':restored}

def bind_Time_component_RTC(lookup,handlers,index):
    """Only the two declared clock dependencies may be component fixtures.

    This is a component contract test, not execution of RTC algorithms. Real
    RTC and Time/FS consumer execution is a separate dedicated hardware family.
    """
    present=[name in lookup for name in (GET,SET)]
    if any(present)and not all(present):raise ValueError('partial Time component RTC dependency')
    originals={GET:0x2004f34,SET:0x2004ec0};allowed=set();rows=[]
    for name,old in originals.items():
        if old not in handlers:raise ValueError('declared Time RTC fixture missing original contract')
        target=lookup[name]if all(present)else old
        if all(present)and index and target==old:raise ValueError('recovered Time RTC dependency remains native')
        callback=handlers.pop(old);handlers[target]=callback;allowed.add(target)
        rows.append({'provider':name,'original_entry':hex(old),'actual_dependency_endpoint':hex(target),
          'component_result_fixture':True,'real_RTC_execution_claimed_here':False})
    return allowed,rows
