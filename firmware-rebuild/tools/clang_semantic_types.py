"""Resolve typedef pointer qualifiers through actual Clang semantic type trees.

The probe uses typeof(type-name), never a cast/value, so qualifiers and array
extents are preserved. Unknown semantic nodes fail closed rather than falling
back to textual typedef replacement.
"""
from dataclasses import dataclass,replace
import gzip,hashlib,json,re,subprocess


@dataclass(frozen=True)
class Type:
    kind:str
    name:str=''
    child:object=None
    args:tuple=()
    qualifiers:tuple=()
    variadic:bool=False
    prototype:bool=True


def children(node):
    return [n for n in node.get('inner',[])if n.get('kind')=='QualType'or n.get('kind','').endswith('Type')]


def qualified(value,words):
    words=tuple(dict.fromkeys((*value.qualifiers,*words)))
    if value.kind=='array':return replace(value,child=qualified(value.child,words),qualifiers=())
    return replace(value,qualifiers=words)


def semantic_type(node):
    kind=node['kind'];inner=children(node)
    if kind in('TypeOfType','TypedefType','ParenType','ElaboratedType'):
        if len(inner)!=1:raise ValueError('ambiguous semantic type wrapper: '+kind)
        return semantic_type(inner[0])
    if kind=='QualType':
        if len(inner)!=1:raise ValueError('ambiguous semantic qualifier')
        return qualified(semantic_type(inner[0]),tuple(node['qualifiers'].split()))
    if kind in('BuiltinType','RecordType','EnumType'):
        return Type('base',node['type']['qualType'])
    if kind=='PointerType':
        if len(inner)!=1:raise ValueError('ambiguous pointer type')
        return Type('pointer',child=semantic_type(inner[0]))
    if kind in('ConstantArrayType','IncompleteArrayType'):
        if len(inner)!=1:raise ValueError('ambiguous array element')
        return Type('array',name=str(node['size'])if kind=='ConstantArrayType'else'',child=semantic_type(inner[0]))
    if kind in('AdjustedType','DecayedType'):
        if len(inner)!=2:raise ValueError('ambiguous adjusted type')
        return semantic_type(inner[1])
    if kind in('FunctionProtoType','FunctionNoProtoType'):
        if not inner or node.get('cc','cdecl')!='cdecl':raise ValueError('unproved function type convention')
        return Type('function',child=semantic_type(inner[0]),args=tuple(semantic_type(n)for n in inner[1:]),
                    variadic=bool(node.get('variadic')),prototype=kind=='FunctionProtoType')
    raise ValueError('unsupported semantic Clang type node: '+kind)


def render(value,declarator='',parameter=False):
    if parameter:value=replace(value,qualifiers=())
    qualifiers=' '.join(value.qualifiers)
    if value.kind=='base':text=' '.join(x for x in(qualifiers,value.name,declarator)if x)
    elif value.kind=='pointer':
        declarator=' '.join(x for x in('*',qualifiers,declarator)if x)
        if value.child.kind in('array','function'):declarator='( '+declarator+' )'
        return render(value.child,declarator)
    elif value.kind=='array':return render(value.child,declarator+' [ '+value.name+' ]')
    elif value.kind=='function':
        args=[render(n,parameter=True)for n in value.args]
        if value.variadic:args.append('...')
        if not args and value.prototype:args=['void']
        return render(value.child,declarator+' ( '+', '.join(args)+' )')
    else:raise ValueError('unknown canonical semantic type')
    return ' '.join(re.findall(r'\.\.\.|[A-Za-z_]\w*|\d+|\S',text))


def resolve(source,cache,texts,compiler,include_dirs,base_ast,*,cache_ast=True):
    """Return raw spelling -> semantic tree using a separate unevaluated TU."""
    if not texts:return {}
    texts=sorted(set(texts));prefix='__bbk_semantic_type_'
    content='#include "'+str(source.resolve()).replace('\\','/')+'"\n'
    content+=''.join('typedef __typeof__('+text+') '+prefix+str(i)+';\n'for i,text in enumerate(texts))
    path=cache/(source.stem+'.semantic-types.c');ast_path=cache/(source.stem+'.semantic-types.AST.json.gz')
    receipt=cache/(source.stem+'.semantic-types.cache.json');diagnostics=cache/(source.stem+'.semantic-types.diagnostics.txt')
    reuse=False
    if cache_ast:
        digest=lambda value:hashlib.sha256(value).hexdigest()
        key={'probe_sha256':digest(content.encode()),'source_sha256':digest(source.read_bytes()),'base_AST_sha256':digest(base_ast.encode()),
             'compiler':str(compiler),'include_dirs':list(map(str,include_dirs))}
        reuse=receipt.exists()and ast_path.exists()and json.loads(receipt.read_text())==key
    path.write_bytes(content.encode())
    if reuse:
        with gzip.open(ast_path,'rt')as stream:raw=stream.read()
    else:
        run=subprocess.run([str(compiler),'--target=s1c33-none-elf','-ffreestanding','-fno-builtin','-fsyntax-only','-Xclang','-ast-dump=json',
            '-I',str(source.parent),*[item for directory in include_dirs for item in('-I',str(directory))],str(path)],capture_output=True,text=True)
        diagnostics.write_text(run.stderr)
        if run.returncode:raise ValueError('semantic typedef probe failed: '+source.name+'\n'+run.stderr)
        raw=run.stdout
        if cache_ast:
            with gzip.open(ast_path,'wt',compresslevel=1)as stream:stream.write(raw)
            receipt.write_text(json.dumps(key,indent=2)+'\n')
    root=json.loads(raw);found={}
    for node in root.get('inner',[]):
        if node.get('kind')=='TypedefDecl'and node.get('name','').startswith(prefix):
            index=int(node['name'][len(prefix):]);inner=children(node)
            if len(inner)!=1:raise ValueError('probe lacks one semantic type')
            found[texts[index]]=semantic_type(inner[0])
    if set(found)!=set(texts):raise ValueError('semantic typedef probes missing results')
    return found
