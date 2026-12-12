"""Name the one Alarm dependency in the frozen Time component tests."""
ALARM='native_alarm_GetNewestAlarmInfo'
ORIGINAL=0x2066cc6

def bind_Time_component_Alarm(lookup,handlers,index):
    """Retain controlled dependency results; do not claim Alarm execution.

    The separate Alarm_service natural exercise executes the real full C
    Time -> Alarm -> FS -> RTC chain with fresh hardware instances.
    """
    if ALARM not in lookup:return set(),[]
    if ORIGINAL not in handlers:raise ValueError('Time Alarm component fixture missing original endpoint')
    target=lookup[ALARM]
    if not isinstance(target,int)or target<=0:raise ValueError('invalid Time Alarm dependency endpoint')
    if index==0 and target!=ORIGINAL:raise ValueError('Time Alarm original endpoint differs from pinned factory')
    if index and target==ORIGINAL:raise ValueError('recovered Time Alarm dependency remains native')
    if target!=ORIGINAL and target in handlers:raise ValueError('duplicate Time Alarm component handler')
    callback=handlers.pop(ORIGINAL);handlers[target]=callback
    return {target},[{'provider':ALARM,'original_entry':hex(ORIGINAL),
        'actual_dependency_endpoint':hex(target),'component_result_fixture':True,
        'real_Alarm_execution_claimed_here':False,
        'historical_raw_event_label_retained_for_frozen_record_identity':True,
        'real_chain_validation':'Alarm_service.exercise_natural with dedicated fresh guests'}]
