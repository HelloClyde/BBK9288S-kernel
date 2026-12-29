"""Pinned Clang C function types; no source-profile guesses or ABI width coercion."""
from pathlib import Path
import gzip,hashlib,json,re,subprocess
from link_c_module import config
def sha(data):return hashlib.sha256(data).hexdigest()

def compiler_va_intrinsic(node):
    # Clang's own implicit stdarg intrinsics carry an internal C++ reference
    # spelling, not a user C prototype. Keep their references/evidence while
    # excluding only these exact BuiltinAttr + isImplicit declarations from
    # a source-level typeof(type-name) semantic probe and public C exports.
    return (node.get('kind')=='FunctionDecl'and node.get('isImplicit')is True
        and node.get('name')in ('__builtin_va_start','__builtin_va_end','__builtin_va_copy')
        and any(c.get('kind')=='BuiltinAttr'for c in node.get('inner',[])))

def walk(node):
    yield node
    for child in node.get('inner',[]):yield from walk(child)

def type_text(typeinfo):return typeinfo.get('desugaredQualType',typeinfo.get('qualType',''))

def function_return_text(raw):
    # Remove the function's own parameter-list from a returned pointer
    # declarator, retaining the pointee function/array type if present.
    match=re.search(r'\(\s*\*+\s*\(',raw)
    if match:
        opening=match.end()-1;depth=0
        for at in range(opening,len(raw)):
            if raw[at]=='(':depth+=1
            elif raw[at]==')':
                depth-=1
                if not depth:return raw[:opening]+raw[at+1:]
        raise ValueError('unbalanced function type: '+raw)
    return raw.split('(',1)[0].strip()

def parse_fresh(source,cache):
    """Check a TU once. Return declarations, references and records in memory.

    The registry and callback validators only consume the result, never a
    persisted AST. Diagnostics and the semantic probe source are still saved.
    Consumers that inspect the raw tree should continue to use parse_one.
    """
    return parse_one(source,cache,reuse=False,cache_ast=False)

def parse_one(source,cache,reuse=True,include_dirs=(),*,cache_ast=True):
    ast_path=cache/(source.stem+'.AST.json.gz');diagnostics=cache/(source.stem+'.diagnostics.txt')
    if cache_ast and reuse and ast_path.exists():
        with gzip.open(ast_path,'rt')as stream:raw=stream.read()
        errors=diagnostics.read_text()
    else:
        run=subprocess.run([str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-ffreestanding','-fno-builtin',
            '-fsyntax-only','-Xclang','-ast-dump=json','-I',str(source.parent),
            *[item for directory in include_dirs for item in ['-I',str(directory)]],str(source)],capture_output=True,text=True)
        errors=run.stderr;diagnostics.write_text(errors)
        assert run.returncode==0,(source.name,errors)
        raw=run.stdout
        if cache_ast:
            with gzip.open(ast_path,'wt',compresslevel=1)as stream:stream.write(raw)
    root=json.loads(raw);typedefs={};records={};anonymous={};nodes=list(walk(root));byid={n.get('id'):n for n in nodes}
    for n in root.get('inner',[]):
        if n.get('kind')=='TypedefDecl'and n.get('name'):
            typedefs[n['name']]=type_text(n['type'])
            for child in walk(n):
                if child.get('kind')=='RecordType'and child.get('decl',{}).get('id')in byid:
                    rec=byid[child['decl']['id']]
                    if rec.get('kind')=='RecordDecl'and not rec.get('name'):
                        anonymous['struct '+n['name']]=rec
        if n.get('kind')=='RecordDecl'and n.get('name'):
            records[n.get('tagUsed','struct')+' '+n['name']]=n
    def expand(text,stack=()):
        tokens=re.findall(r'\.\.\.|[A-Za-z_]\w*|\d+|\S',text);parts=[];tag=False
        for token in tokens:
            if token in ['struct','union','enum']:parts.append(token);tag=True;continue
            if tag:parts.append(token);tag=False;continue
            if token in typedefs and token not in stack:
                parts.append(expand(typedefs[token],stack+(token,)))
            else:parts.append(token)
        return re.sub(r'\s+',' ',' '.join(parts)).strip()
    # Function-pointer fields do not carry a recursively desugared QualType
    # string. A textual expansion turns `const PointerAlias` into const pointee
    # there. Query Clang's semantic Type/QualType tree for typedef pointer types
    # before removing only a parameter's outermost qualifiers.
    from clang_semantic_types import resolve,render
    spellings=set()
    for node in root.get('inner',[]):
        if node.get('kind')=='FunctionDecl'and not compiler_va_intrinsic(node):
            spellings.add(function_return_text(node['type']['qualType']))
            spellings.update(type_text(c['type'])for c in node.get('inner',[])if c.get('kind')=='ParmVarDecl')
    for node in {**records,**anonymous}.values():
        spellings.update(type_text(c['type'])for c in node.get('inner',[])if c.get('kind')=='FieldDecl')
    semantic=resolve(source,cache,[text for text in spellings if '*'in expand(text)and
        ('('in text or any(token in typedefs for token in re.findall(r'[A-Za-z_]\w*',text)))],config.TOOLCHAIN/'clang.exe',include_dirs,raw,cache_ast=cache_ast)
    def canonical(text,parameter=False):
        if text in semantic:return render(semantic[text],parameter=parameter)
        result=expand(text)
        if parameter:
            tokens=result.split(' ')
            # Parameter top-level qualifiers do not distinguish function types.
            last=max([i for i,t in enumerate(tokens)if t in ['*',')']]+[-1])
            result=' '.join(t for i,t in enumerate(tokens)if t not in ['const','volatile','restrict','__restrict']or(last>=0 and i<last))
        return result
    def record_info(name,node):
        return {'name':name,'tagged':bool(node.get('name')),'complete':bool(node.get('completeDefinition')),
            'attributes':[c['kind']for c in node.get('inner',[])if c.get('kind','').endswith('Attr')],
            'fields':[{'name':c.get('name'),'type':canonical(type_text(c['type'])),
                'bitfield':bool(c.get('isBitfield')),'bitfield_width':[n.get('value')for n in walk(c)if n.get('kind')=='ConstantExpr']
                }for c in node.get('inner',[])if c.get('kind')=='FieldDecl']}
    record_rows={name:record_info(name,node)for name,node in {**records,**anonymous}.items()}
    declarations=[];calls=[]
    for n in root.get('inner',[]):
        if n.get('kind')!='FunctionDecl' or not n.get('name')or compiler_va_intrinsic(n):continue
        children=n.get('inner',[]);definition=any(c.get('kind')=='CompoundStmt'for c in children)
        raw=n['type']['qualType'];return_type=function_return_text(raw)
        signature={'return':canonical(return_type),'parameters':[canonical(type_text(c['type']),True)for c in children if c.get('kind')=='ParmVarDecl'],
            'variadic':bool(n.get('variadic')),'unspecified_parameters':raw.endswith('()')}
        row={'name':n['name'],'TU':source.name,'raw_type':raw,'signature':signature,
            'definition':definition,'storage':n.get('storageClass','external'),'used':bool(n.get('isUsed')),
            'contains_inline_assembly':any(c.get('kind')in ('GCCAsmStmt','MSAsmStmt')for c in walk(n)),
            'attributes':sorted(c['kind']for c in children if c.get('kind','').endswith('Attr')),
            'noreturn':bool(re.search(r'__attribute__\s*\(\(\s*noreturn\s*\)\)\s*$',raw))or any(c.get('kind')in ('NoReturnAttr','C11NoReturnAttr')for c in children),
            'location':n.get('loc',{}),'range':n.get('range',{})}
        declarations.append(row)
        if definition:
            for child in walk(n):
                if child.get('kind')=='DeclRefExpr'and child.get('referencedDecl',{}).get('kind')=='FunctionDecl':
                    ref=child['referencedDecl'];calls.append({'caller':n['name'],'callee':ref['name'],'TU':source.name,
                        'visible_type':ref.get('type',{}).get('qualType'),'location':child.get('range',{}).get('begin',{})})
    for n in root.get('inner',[]):
        if n.get('kind')!='VarDecl':continue
        for child in walk(n):
            if child.get('kind')=='DeclRefExpr'and child.get('referencedDecl',{}).get('kind')=='FunctionDecl':
                ref=child['referencedDecl'];calls.append({'caller':'initializer:'+n.get('name',''),'callee':ref['name'],'TU':source.name,
                    'visible_type':ref.get('type',{}).get('qualType'),'location':child.get('range',{}).get('begin',{})})
    return {'TU':source.name,'source_sha256':sha(source.read_bytes()),'declarations':declarations,'function_references':calls,
        'record_types':record_rows,'typedefs':typedefs,'diagnostics':errors,
        'compiler_implicit_intrinsics':[{'name':n['name'],'raw_internal_type':n['type']['qualType'],'isImplicit':True,'BuiltinAttr':True,'public_C_type_probe_excluded':True}for n in root.get('inner',[])if compiler_va_intrinsic(n)]}
