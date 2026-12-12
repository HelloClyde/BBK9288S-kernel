"""Recovered Toolbar/Tree53: 281 ordinary logical records and four separate
uninitialized inactive-tail observations; legal long-label overflow remains a
separate safety issue. Stock Widget scenarios execute real Font/GC and pixel
paths. This module never constructs, compiles or loads a VM or changes a PC.
"""
from pathlib import Path
from contextlib import contextmanager
import collections,json
from test_c_recovery import STOP
from oracle_module_ownership import _require,validate_live_module_pair
from guest_cleanup import finish_cleanup
NATIVE=(('native_gui_toolbar_HitTest', '0x20168b4', '0x20168ec', 'gui_toolbar_items.c', 'unsigned'),
 ('native_gui_toolbar_FindPressed', '0x20168ec', '0x2016910', 'gui_toolbar_items.c', 'unsigned'),
 ('native_gui_toolbar_SetEnabled', '0x2016910', '0x201692c', 'gui_toolbar_items.c', 'void'),
 ('native_gui_toolbar_LayoutItem', '0x2016cc4', '0x2016d62', 'gui_toolbar_items.c', 'void'),
 ('native_gui_toolbar_ErasePressed', '0x201692c', '0x20169d6', 'gui_toolbar_paint.c', 'void'),
 ('native_gui_toolbar_DrawUp', '0x20169d6', '0x2016a94', 'gui_toolbar_paint.c', 'void'),
 ('native_gui_toolbar_DrawDown', '0x2016a94', '0x2016b4e', 'gui_toolbar_paint.c', 'void'),
 ('native_gui_toolbar_Paint', '0x2016b4e', '0x2016cc4', 'gui_toolbar_paint.c', 'void'),
 ('native_gui_toolbar_proc', '0x2016d62', '0x201717c', 'gui_toolbar_proc.c', 'int'),
 ('native_gui_tree_Init', '0x20171c4', '0x2017292', 'gui_treeview_items.c', 'unsigned'),
 ('native_gui_tree_FindParentNode', '0x2017292', '0x20172c4', 'gui_treeview_items.c', 'unsigned'),
 ('native_gui_tree_FindParent', '0x20172c4', '0x20172e0', 'gui_treeview_items.c', 'unsigned'),
 ('native_gui_tree_FindPrevious', '0x20172e0', '0x2017322', 'gui_treeview_items.c', 'unsigned'),
 ('native_gui_tree_CountVisibleNode', '0x201734e', '0x2017388', 'gui_treeview_items.c', 'unsigned'),
 ('native_gui_tree_CountVisible', '0x2017388', '0x201739c', 'gui_treeview_items.c', 'unsigned'),
 ('native_gui_tree_DepthNode', '0x201739c', '0x20173f4', 'gui_treeview_items.c', 'unsigned'),
 ('native_gui_tree_Depth', '0x20173f4', '0x2017412', 'gui_treeview_items.c', 'unsigned'),
 ('native_gui_tree_MeasureNode', '0x2017412', '0x20174ae', 'gui_treeview_items.c', 'unsigned'),
 ('native_gui_tree_Measure', '0x20174ae', '0x20174be', 'gui_treeview_items.c', 'unsigned'),
 ('native_gui_tree_FreeNode', '0x20174be', '0x2017500', 'gui_treeview_items.c', 'void'),
 ('native_gui_tree_DeleteItem', '0x2017500', '0x201759e', 'gui_treeview_items.c', 'void'),
 ('native_gui_tree_Destroy', '0x201759e', '0x20175b8', 'gui_treeview_items.c', 'void'),
 ('native_gui_tree_FindTextNode', '0x20175b8', '0x20175f2', 'gui_treeview_items.c', 'unsigned'),
 ('native_gui_tree_FindText', '0x20175f2', '0x2017604', 'gui_treeview_items.c', 'unsigned'),
 ('native_gui_tree_FindID', '0x2017604', '0x201764e', 'gui_treeview_items.c', 'unsigned'),
 ('native_gui_tree_CountBranch', '0x201764e', '0x201768e', 'gui_treeview_items.c', 'unsigned'),
 ('native_gui_tree_PreviousSpan', '0x201768e', '0x20176b2', 'gui_treeview_items.c', 'unsigned'),
 ('native_gui_tree_FollowingSpan', '0x20176b2', '0x20176ce', 'gui_treeview_items.c', 'unsigned'),
 ('native_gui_tree_InsertNode', '0x20176ce', '0x20177e0', 'gui_treeview_items.c', 'void'),
 ('native_gui_tree_FindByOrdinalNode', '0x2017d36', '0x2017d8c', 'gui_treeview_ordinals.c', 'unsigned'),
 ('native_gui_tree_FindByOrdinal', '0x2017d8c', '0x2017da0', 'gui_treeview_ordinals.c', 'unsigned'),
 ('native_gui_tree_ItemOrdinalNode', '0x2017da0', '0x2017df4', 'gui_treeview_ordinals.c', 'unsigned'),
 ('native_gui_tree_ItemOrdinal', '0x2017df4', '0x2017e08', 'gui_treeview_ordinals.c', 'unsigned'),
 ('native_gui_tree_DrawItem', '0x20177e0', '0x2017aaa', 'gui_treeview_paint.c', 'void'),
 ('native_gui_tree_PaintWalk', '0x2017aaa', '0x2017b80', 'gui_treeview_paint.c', 'void'),
 ('native_gui_tree_UpdateVScroll', '0x2017b80', '0x2017c10', 'gui_treeview_paint.c', 'unsigned'),
 ('native_gui_tree_UpdateHScroll', '0x2017c10', '0x2017c96', 'gui_treeview_paint.c', 'unsigned'),
 ('native_gui_tree_Paint', '0x2017c96', '0x2017d36', 'gui_treeview_paint.c', 'void'),
 ('native_gui_treeview_proc', '0x2017e08', '0x2018ffa', 'gui_treeview_proc.c', 'int'),
 ('native_gui_GetTextExtent', '0x2027520', '0x202755a', 'gui_control_text_helpers.c', 'void'),
 ('native_gui_DisabledTextOut', '0x2038d88', '0x2038dec', 'gui_control_text_helpers.c', 'void'),
 ('native_gui_FocusRect', '0x2020bd0', '0x2020fe8', 'gui_focus_rect.c', 'void'),
 ('native_gui_DrawIcon', '0x202608a', '0x20263ce', 'gui_icon_draw.c', 'void'),
 ('native_gui_bitmap_CopyPart', '0x201d790', '0x201d7d8', 'gui_bitmap_part.c', 'void'),
 ('native_gui_FillBoxWithBitmapPart', '0x201d7d8', '0x201dae4', 'gui_bitmap_part.c', 'void'),
 ('native_gui_bmp_ReadFileHeader', '0x2027ff2', '0x2028054', 'gui_bitmap_memory.c', 'int'),
 ('native_gui_bmp_ReadInfoHeader', '0x2028054', '0x2028118', 'gui_bitmap_memory.c', 'int'),
 ('native_gui_bmp_ReadPalette', '0x2028118', '0x2028146', 'gui_bitmap_memory.c', 'int'),
 ('native_gui_LoadMyBitmapFromBmpMemory', '0x2028146', '0x2028238', 'gui_bitmap_memory.c', 'int'),
 ('native_gui_LoadBitmapFromBmpMemory', '0x2028238', '0x202831c', 'gui_bitmap_memory.c', 'int'),
 ('native_gui_gal_Width', '0x2019010', '0x2019014', 'gui_gal_properties.c', 'int'),
 ('native_gui_gal_Height', '0x2019014', '0x201901a', 'gui_gal_properties.c', 'int'),
 ('native_gui_gal_Colors', '0x201901a', '0x2019020', 'gui_gal_properties.c', 'int'))
FAMILY_FUNCTIONS=tuple(r[0]for r in NATIVE)
VOID_CONTRACTS=tuple(r[0]for r in NATIVE if r[4]=="void")
EXTRA_EXERCISES=('exercise_stock_widgets','exercise_drawing_memory')
EXPECTED_COUNTS={'exercise':{'cases':209,'function_calls':209},
 'exercise_stock_widgets':{'cases':2,'function_calls':2},
 'exercise_drawing_memory':{'cases':70,'function_calls':70,'input_domain_observations':4}}
REQUIRED_FRESH_HARDWARE_GUESTS=True
DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True
GUEST_INPUT_CONTEXT='widgets_inputs'
REQUIRED_C_PROVIDERS=('native_gui_GetWindowAdditionalData2','native_gui_SetWindowAdditionalData2',
 'native_gui_messagebox_GetSmallSystemIcon','native_gui_bitmap_Pitch','native_gui_ExpandMyBitmap',
 'native_gui_GetSysCharWidth','native_gui_GetSysCharHeight','native_runtime_initialize_data')
_VISITS=[]

def _validate(guests,lookup):
    if len(guests)!=3 or len(lookup)!=3:raise ValueError('Widget53 requires three caller-owned guests')
    contexts=[getattr(g,GUEST_INPUT_CONTEXT,None)for g in guests]
    spec=contexts[0]['profile']if isinstance(contexts[0],dict)else None
    for i,(g,c)in enumerate(zip(guests,contexts)):
        if not isinstance(c,dict)or set(c)!={'profile','module','kernel','breakpoints','fresh_hardware_family'}:raise ValueError('precise Widget53 input context required')
        if c['fresh_hardware_family']!='GUI_widgets53'or set(c['breakpoints'])!={STOP}:raise ValueError('dedicated Widget53 family/STOP differs')
        if c['profile']is not spec:raise ValueError('Widget53 profile identity differs')
        if _require(g,c['module'],lookup[i]).index!=i:raise ValueError('Widget53 owner implementation order differs')
        table={r['name']:r for r in spec['functions']}
        for name,start,end,filename,result in NATIVE:
            r=table.get(name)
            if r is None or (r['start'],r['end'],r['source'],r['return'])!=(start,end,filename,result):raise ValueError('Widget53 original range/C source/return differs: '+name)
        if not set(REQUIRED_C_PROVIDERS)<=table.keys():raise ValueError('Widget53 shared dependency closure incomplete')
        for alias,provider in(('native_gui_lifecycle_ToolbarProc','native_gui_toolbar_proc'),('native_gui_lifecycle_TreeViewProc','native_gui_treeview_proc')):
            if spec['bindings'].get(alias)!=provider or lookup[i].get(alias)!=lookup[i][provider]:raise ValueError('class producer does not select actual C Widget callback')
    validate_live_module_pair(guests[1:],[c['module']for c in contexts[1:]],lookup[1:])
    return contexts

@contextmanager
def _lease(guests,lookup,kind,out):
    contexts=_validate(guests,lookup);saved=[];primary=None
    try:
        for g,c in zip(guests,contexts):
            before=dict(vars(g));aliases={}
            if kind=='services':
                aliases={'text_rendering_inputs':{'profile':c['profile'],'module':c['module'],'breakpoints':frozenset({STOP})},'fillbox_inputs':{'profile':c['profile'],'module':c['module']}}
            else:aliases={'gui_lifecycle_inputs':{**c,'fresh_hardware_family':'GUI_lifecycle58'}}
            if any(hasattr(g,n)for n in aliases):raise ValueError('refusing an existing Widget component metadata attribute')
            saved.append((g,before,aliases))
            for name,value in aliases.items():setattr(g,name,value)
        yield
    except BaseException as error:primary=error;raise
    finally:
        errors=[]
        for g,before,aliases in reversed(saved):
            try:
                for name,value in aliases.items():
                    if getattr(g,name)is not value:raise AssertionError('Widget input alias changed: '+name)
                    delattr(g,name)
                if vars(g).keys()!=before.keys()or any(vars(g)[k]is not v for k,v in before.items()):raise AssertionError('Widget caller namespace identity changed')
            except BaseException as error:errors.append({'kind':'Widget53-component-lease','error':repr(error)})
        out=Path(out);out.mkdir(parents=True,exist_ok=True)
        (out/'Widget-component-namespace-lease.json').write_text(json.dumps({'result':'PASS_RESTORED'if not errors else'FAIL','errors':errors,'primary_error':repr(primary)if primary else None})+'\n')
        finish_cleanup(errors,primary)

def _result(result,key):
    visits=result[key]
    if visits[0]!=visits[1]or visits[0]!=visits[2]:raise AssertionError('actual Widget provider visit counts differ')
    _VISITS.append(visits)
    result={**result,'scoped_result':result.get('result'),'result':'PASS'}
    if 'per_function'not in result:result['per_function']=dict(collections.Counter(r['function']for r in result['cases']))
    return result

def exercise(guests,lookup,out):
    from test_gui_widget_services_partial import exercise as run
    _VISITS.clear()
    with _lease(guests,lookup,'services',out):result=run(guests,lookup,out)
    return _result(result,'actual_entry_counts')

def exercise_stock_widgets(guests,lookup,out):
    from test_gui_widgets_natural import exercise as run
    import os
    if any(os.environ.get(n)for n in('WIDGET_CASE','WIDGET_LONG','WIDGET_LONG_EVIDENCE')):raise ValueError('diagnostic Widget environment must not steer ordinary public validation')
    with _lease(guests,lookup,'stock',out):result=run(guests,lookup,out)
    if result['case_count']!=2:raise AssertionError('both complete stock Widget scenarios required')
    return _result(result,'actual_subject_visits')

def exercise_drawing_memory(guests,lookup,out):
    from test_gui_widget_drawing_memory import exercise as run
    with _lease(guests,lookup,'drawing',out):result=run(guests,lookup,out)
    result=_result(result,'actual_provider_visits')
    if len(_VISITS)!=3:raise AssertionError('Widget53 public entry order differs')
    covered={n for n in FAMILY_FUNCTIONS if any(all(v.get(n,0)>0 for v in visits)for visits in _VISITS)}
    if covered!=set(FAMILY_FUNCTIONS):raise AssertionError('unobserved actual Widget C providers: '+repr(set(FAMILY_FUNCTIONS)-covered))
    result['complete53_actual_body_entry_coverage']=sorted(covered)
    return result

REQUIRED_SUBJECT_COVERAGE=('native_gui_DisabledTextOut',
 'native_gui_DrawIcon',
 'native_gui_FillBoxWithBitmapPart',
 'native_gui_FocusRect',
 'native_gui_GetTextExtent',
 'native_gui_LoadBitmapFromBmpMemory',
 'native_gui_LoadMyBitmapFromBmpMemory',
 'native_gui_bitmap_CopyPart',
 'native_gui_bmp_ReadFileHeader',
 'native_gui_bmp_ReadInfoHeader',
 'native_gui_bmp_ReadPalette',
 'native_gui_gal_Colors',
 'native_gui_gal_Height',
 'native_gui_gal_Width',
 'native_gui_toolbar_FindPressed',
 'native_gui_toolbar_HitTest',
 'native_gui_toolbar_SetEnabled',
 'native_gui_toolbar_proc',
 'native_gui_tree_CountBranch',
 'native_gui_tree_CountVisible',
 'native_gui_tree_CountVisibleNode',
 'native_gui_tree_DeleteItem',
 'native_gui_tree_Depth',
 'native_gui_tree_DepthNode',
 'native_gui_tree_Destroy',
 'native_gui_tree_FindByOrdinal',
 'native_gui_tree_FindByOrdinalNode',
 'native_gui_tree_FindID',
 'native_gui_tree_FindParent',
 'native_gui_tree_FindParentNode',
 'native_gui_tree_FindPrevious',
 'native_gui_tree_FindText',
 'native_gui_tree_FindTextNode',
 'native_gui_tree_FollowingSpan',
 'native_gui_tree_FreeNode',
 'native_gui_tree_Init',
 'native_gui_tree_InsertNode',
 'native_gui_tree_ItemOrdinal',
 'native_gui_tree_ItemOrdinalNode',
 'native_gui_tree_Measure',
 'native_gui_tree_MeasureNode',
 'native_gui_tree_PreviousSpan',
 'native_gui_treeview_proc')
