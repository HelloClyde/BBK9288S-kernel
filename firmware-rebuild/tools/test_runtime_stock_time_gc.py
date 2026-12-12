"""Additional natural Time confirmation scenario with real owned GC lifecycle.

Separate from the frozen Time107 custom-GAL regression. The original business
case source, event sequence, inputs, output assertions and pixel comparison are
imported unchanged. The only added input is real typed GAL/GC allocation fields.
"""
from pathlib import Path
import collections,json
import test_runtime_time_settings as runtime
import time_settings_cases_gui as cases
from gui_actual_gc_time_input import stock_time_scope,ALLOC,CLONE,MAP,FREE,FREEGC

def exercise(guests,lookup,out):
    previous=cases.FILTER
    try:
        cases.FILTER='natural-change-confirm-yes'
        with runtime.adapters_for(guests,lookup,out,gui=True)as(adapters,rows):
            with stock_time_scope(adapters,rows,out):result=cases.exercise(adapters,rows,out)
        assert result['case_count']==1
        assert result['cases'][0]['label']=='natural-change-confirm-yes'
        traces=json.loads((Path(out)/'stock-GC-actual-lifecycle.json').read_text())
        assert traces['result']=='PASS'
        counts=[r['counts']for r in traces['implementations']]
        assert counts[0]==counts[1]==counts[2],counts
        for row in counts:
            for name in (ALLOC,CLONE,MAP,FREE,FREEGC):assert row.get(name,0)>0,(name,row)
        result.update(function_calls=sum(result['per_function'].values()),additional_independent_stock_GC_case=True,
                      actual_GC_counts=counts,scope=traces['scope'],whole_system_C_complete=False)
        return result
    finally:cases.FILTER=previous
