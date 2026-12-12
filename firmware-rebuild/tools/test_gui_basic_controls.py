"""Button/static case source preserved; non-equal registration calls separate."""
import collections
from test_gui_basic_controls_cases import FAMILY_FUNCTIONS,VOID_CONTRACTS,exercise
from test_gui_basic_controls_cases import exercise_registration_correction as _registration

EXTRA_EXERCISES=('exercise_registration_correction',)
EXPECTED_COUNTS={'exercise':{'cases':1683,'function_calls':1683},
    'exercise_registration_correction':{'cases':4,'function_calls':4,'intentional_differences':6}}

def exercise_registration_correction(guests,lookup,out):
    result=_registration(guests,lookup,out)
    ordinary=collections.Counter(row['function']for row in result['cases'])
    observed=collections.Counter('native_gui_'+row['widget']+'_register'for row in result['intentional_differences'])
    assert ordinary+observed==collections.Counter(result['per_function'])
    assert sum(ordinary.values())==4 and sum(observed.values())==6
    assert result['function_calls']==sum(ordinary.values())+sum(observed.values())==10
    result['actual_function_calls_including_domain_observations']=result['function_calls']
    result['actual_per_function_including_domain_observations']=result['per_function']
    result['domain_observation_calls_excluded_from_normal_counts']=dict(observed)
    result['function_calls']=sum(ordinary.values());result['per_function']=dict(ordinary)
    return result
