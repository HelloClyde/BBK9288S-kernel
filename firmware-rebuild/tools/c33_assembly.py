"""Qualify decoder mnemonics against the actual C33 assembler, word by word.

Unknown, rejected and non-canonical encodings stay explicit .short values.
They must never be described as recovered/relocatable source code.
"""
import gzip,hashlib,json,re,struct,subprocess
from pathlib import Path

BRANCHES={'jr','jreq','jrne','jrgt','jrge','jrlt','jrle','jrugt','jruge','jrult','jrule',
          'jrc','jrnc','jrv','jrnv','jrn','jrnn','jp','call'}

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def normalize(text):
    mnemonic=text.split(' ',1)[0]
    if mnemonic.startswith(('.','?')) or mnemonic in ('unknown','illegal','undefined'):
        return None
    base=mnemonic.removesuffix('.d')
    if base in BRANCHES:
        if base in ('jp','call')and re.fullmatch(r'\S+ %r(?:[0-9]|1[0-5])',text):
            return text
        match=re.fullmatch(r'(\S+) (-?(?:0x[0-9a-f]+|[0-9]+))',text)
        if not match:return None
        displacement=int(match[2],0)
        if displacement%2:return None
        # QEMU prints bytes; this assembler's integer operand is halfwords.
        return f'{match[1]} {displacement//2}'
    return text

def symbols(path,readelf):
    output=subprocess.check_output([str(readelf),'--symbols',str(path)],text=True)
    result={}
    for line in output.splitlines():
        fields=line.split()
        if len(fields)>=8 and fields[0].rstrip(':').isdigit():
            result[fields[7]]=int(fields[1],16)
    return result

def qualify(qemu,kernel,tc,out,refresh=False):
    cache=out/'opcode-map.json.gz'
    tools={name:sha(path)for name,path in {'qemu':qemu,'clang':tc/'clang.exe',
           'objcopy':tc/'llvm-objcopy.exe','readelf':tc/'llvm-readelf.exe'}.items()}
    tools['recipe']=sha(Path(__file__))
    tools['decoder_recipe']=sha(Path(__file__).with_name('qmp_disasm.py'))
    if cache.exists() and not refresh:
        with gzip.open(cache,'rt',encoding='utf-8')as f:data=json.load(f)
        if data['tools']==tools:return data
    from qmp_disasm import Decoder
    with Decoder(qemu,kernel,out)as decoder:decoded=decoder.opcode_table()
    entries=[{'word':i,'disassembly':decoded[i],'assembly':normalize(decoded[i]),
              'fallback':None}for i in range(65536)]
    for e in entries:
        if e['assembly'] is None:e['fallback']='decoder did not identify an assembly instruction'
    source,obj,binary=out/'opcode-probe.s',out/'opcode-probe.o',out/'opcode-probe.bin'
    for attempt in range(5):
        lines=['.text'];line_word={}
        for e in entries:
            lines.append(f'word_{e["word"]:04x}:')
            lines.append(' '+(e['assembly']if e['fallback']is None else f'.short {e["word"]:#x}'))
            line_word[len(lines)]=e['word']
        lines.append('word_end:')
        source.write_text('\n'.join(lines)+'\n',encoding='ascii',newline='\n')
        proc=subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf','-ferror-limit=0',
            '-c',str(source),'-o',str(obj)],capture_output=True,text=True)
        (out/f'opcode-assembler-{attempt}.txt').write_text(proc.stderr,encoding='utf-8',newline='\n')
        if proc.returncode:
            rejected={}
            for match in re.finditer(r':(\d+):\d+: error: ([^\n]+)',proc.stderr):
                word=line_word.get(int(match[1]))
                if word is not None:rejected[word]=match[2]
            if not rejected:raise ValueError('assembler failed without an attributable instruction error')
            changed=0
            for word,reason in rejected.items():
                if entries[word]['fallback']is None:
                    text=entries[word]['assembly']
                    operand=re.search(r'(?<=, )0x([0-9a-f]+)$',text)
                    value=int(operand[1],16)if operand else 0
                    signed=value-0x100000000 if value>=0x80000000 else value-64
                    if 'range [-32, 31]'in reason and operand and -32<=signed<0:
                        # Decoder shows unsigned low six bits. The assembler
                        # expects their signed spelling, also after explicit EXT.
                        entries[word]['assembly']=text[:operand.start()]+str(signed)
                        changed+=1;continue
                    if 'shift amount'in reason and operand and int(operand[1],16)==0:
                        entries[word]['assembly']=text[:operand.start()]+'8'
                        changed+=1;continue
                    entries[word]['fallback']='assembler rejected: '+reason;changed+=1
            if not changed:raise ValueError('assembler rejected explicit raw preservation')
            continue
        subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary','--only-section=.text',str(obj),str(binary)],check=True)
        raw=binary.read_bytes();labels=symbols(obj,tc/'llvm-readelf.exe');changed=0
        for e in entries:
            i=e['word'];start=labels[f'word_{i:04x}'];end=labels[f'word_{i+1:04x}']if i<65535 else labels['word_end']
            actual=raw[start:end];expected=struct.pack('<H',i)
            if actual!=expected:
                if e['fallback']is not None:raise ValueError('assembler corrupted a preserved halfword')
                e['fallback']='assembler changed encoding: '+actual.hex();changed+=1
        if not changed:
            assert raw==struct.pack('<65536H',*range(65536))
            break
    else:raise ValueError('opcode qualification did not converge')
    summary={'all_65536_encodings_byte_exact':True,
        'mnemonic_words':sum(e['fallback']is None for e in entries),
        'raw_fallback_words':sum(e['fallback']is not None for e in entries),
        'cpu_executed':False,'tools':tools}
    data={'tools':tools,'summary':summary,'entries':entries}
    with gzip.open(cache,'wt',encoding='utf-8',newline='\n')as f:json.dump(data,f,ensure_ascii=True)
    (out/'opcode-validation.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8',newline='\n')
    return data
