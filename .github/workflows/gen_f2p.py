from itertools import count
from json      import dump
from math      import prod
from os.path   import join
from sys       import argv

types = {
          'i1' : ('int' , 1   , 'integer(kind=1)'),
          'i2' : ('int' , 2   , 'integer(kind=2)'),
          'i4' : ('int' , 4   , 'integer(kind=4)'),
          'i8' : ('int' , 8   , 'integer(kind=8)'),
          'iD' : ('int' , None, 'integer'),
          'r4' : ('real', 4   , 'real(kind=4)'),
          'r8' : ('real', 8   , 'real(kind=8)'),
          'rD' : ('real', None, 'real'),
          'z4' : ('cplx', 4   , 'complex(kind=4)'),
          'z8' : ('cplx', 8   , 'complex(kind=8)'),
          'l1' : ('logi', 1   , 'logical(kind=1)'),
          'l2' : ('logi', 2   , 'logical(kind=2)'),
          'l4' : ('logi', 4   , 'logical(kind=4)'),
          'l8' : ('logi', 8   , 'logical(kind=8)'),
          'lD' : ('logi', None, 'logical'),
          'c1' : ('char', 1   , 'character(len=1)'),
          'c16': ('char', 16  , 'character(len=16)'),
        }

fmts = {
         'int' : "'(a,*(1x,i0))'",
         'real': "'(a,*(1x,es26.17e3))'",
         'cplx': "'(a,*(1x,es26.17e3))'",
         'logi': "'(a,*(1x,l1))'",
         'char': "'(a,*(1x,\"|\",a,\"|\"))'",
       }

typedefs = '''    type t_simple
        integer(kind=4)   :: i
        real(kind=8)      :: r
        logical           :: l
        character(len=8)  :: c
        complex(kind=8)   :: z
        integer(kind=8)   :: k8
        real(kind=4)      :: r4
    endtype t_simple
    type t_arr
        integer(kind=4)   :: ia(3)
        real(kind=8)      :: ra(2,3)
    endtype t_arr
    type t_nest
        type(t_simple)    :: s
        type(t_simple)    :: sa(2)
        integer(kind=8)   :: k
    endtype t_nest
    type t_alloc
        integer(kind=4)            :: n
        real(kind=8), allocatable  :: x(:)
    endtype t_alloc
    type t_init
        integer(kind=4)   :: i = 7
        real(kind=8)      :: r = 2.5d0
        logical           :: l = .true.
    endtype t_init'''

dup = '''module dup
    use, intrinsic :: iso_c_binding
    implicit none
    type t
        integer          :: n       = 5
        real(kind=8)     :: dt      = 41.0d0
        character(len=3) :: ens     = 'NVE'
        character(len=4) :: tags(2) = [ 'abcd', 'efgh' ]
    endtype t
    integer          :: x        = 7
    real(kind=8)     :: d        = 1.5d0
    character(len=3) :: s        = 'NVE'
    character(len=4) :: names(2) = [ 'abcd', 'efgh' ]
    type(t)          :: tv
contains
    subroutine dup_set(v) bind(c, name='dup_set')
        integer(c_int), value :: v
        x     = v
        d     = dble(v)
        tv%n  = v
        tv%dt = dble(v)
    endsubroutine dup_set
    integer(c_int) function dup_getx() bind(c, name='dup_getx')
        dup_getx = int(x, c_int)
    endfunction dup_getx
    integer(c_int) function dup_gettvn() bind(c, name='dup_gettvn')
        dup_gettvn = int(tv%n, c_int)
    endfunction dup_gettvn
endmodule dup
'''

seeds = count(1)
items = []
decls = {}
fills = []
dumps = []
lines = []

def makeValues(tag, n, seed):
    cat, kind, _ = types[tag]
    vals = []
    for e in range(n):
        if cat == 'int':
            v = (seed % 40 + 1 + e) if kind == 1 else (seed*10 % 20000 + 1 + e)
            vals.append(-v if e % 3 == 2 else v)
        elif cat == 'real':
            v = seed % 1000 + 0.25*(e+1)
            vals.append(-v if e % 3 == 2 else v)
        elif cat == 'cplx':
            vals.append([ seed % 1000 + 0.5*(e+1), -(seed % 1000 + 0.25*e) ])
        elif cat == 'logi':
            vals.append((seed + e) % 2 == 0)
        elif kind == 1:
            vals.append(chr(ord('a') + (seed + e) % 26))
        else:
            vals.append(f'v{seed}_{e}'[:kind])
    return vals

def makeNewValues(tag, vals):
    cat, kind, _ = types[tag]
    if cat == 'int':
        return [ v + 5 for v in vals ]
    if cat == 'real':
        return [ v*2 + 0.5 for v in vals ]
    if cat == 'cplx':
        return [ [ v[1] + 1.0, v[0] ] for v in vals ]
    if cat == 'logi':
        return [ not v for v in vals ]
    if kind == 1:
        return [ chr(ord('a') + (ord(v) - ord('a') + 7) % 26) for v in vals ]
    return [ ('w' + v[1:])[:kind] for v in vals ]

def formatLiteral(tag, v, suffix=None):
    cat, kind, _ = types[tag]
    suffix = suffix or (f'_{kind}' if kind else '')
    if cat == 'int':
        return f'{v}{suffix}'
    if cat == 'real':
        return f'{v!r}{suffix}'
    if cat == 'cplx':
        return f'({v[0]!r}{suffix},{v[1]!r}{suffix})'
    if cat == 'logi':
        return ('.true.' if v else '.false.') + suffix
    return "'" + v + "'"

def formatInit(tag, vals, shape):
    cat, kind, _ = types[tag]
    body = ', '.join(formatLiteral(tag, v) for v in vals)
    body = f'[character(len={kind}) :: {body}]' if cat == 'char' else f'[{body}]'
    if len(shape) == 1:
        return body
    return f'reshape({body}, [{", ".join(map(str, shape))}])'

def addVariable(mod, name, tag, attr, shape=(), lb=None, target=None, protected=False, bindc=None):
    cat, kind, spec = types[tag]
    vals   = makeValues(tag, prod(shape), next(seeds))
    new    = makeNewValues(tag, vals)
    lb     = lb or [1]*len(shape)
    bounds = ', '.join(f'{l}:{l+d-1}' if l != 1 else f'{d}' for l, d in zip(lb, shape))
    dims   = f'({bounds})' if shape else ''
    defer  = '(' + ','.join([':']*len(shape)) + ')' if shape else ''
    extra  = ', protected' if protected else ''
    init   = formatInit(tag, vals, shape) if shape else formatLiteral(tag, vals[0])
    if bindc:
        spec   = bindc[0]
        extra += ', bind(c' + (f", name='{bindc[1]}'" if bindc[1] else '') + ')'
        init   = formatLiteral(tag, vals[0], bindc[2])
    if attr == 'param':
        decls.setdefault(mod, []).append(f'{spec}, parameter :: {name}{dims} = {init}')
    elif attr == 'init':
        decls.setdefault(mod, []).append(f'{spec}{extra} :: {name}{dims} = {init}')
    elif attr in [ 'noinit', 'target' ]:
        decls.setdefault(mod, []).append(f'{spec}{", target" if attr == "target" else ""}{extra} :: {name}{dims}')
        fills.append(f'{name} = {init}')
    elif attr in [ 'alloc', 'alloc_un' ]:
        decls.setdefault(mod, []).append(f'{spec}, allocatable :: {name}{defer}')
        if attr == 'alloc':
            fills.append(f'allocate({name}({", ".join(map(str, shape))}))')
            fills.append(f'{name} = {init}')
    else:
        decls.setdefault(mod, []).append(f'{spec}, pointer :: {name}{defer} => null()')
        if attr == 'ptr':
            fills.append(f'{name} => {target["var"]}')
    key   = f'ext:{name}' if mod == 'coll_ext' else name
    write = f"write(u,{fmts[cat]}) '{key}', {name}"
    if attr in [ 'alloc', 'alloc_un' ]:
        write = f"if (allocated({name})) then\n    {write}\nelse\n    write(u,'(a,1x,a)') '{key}', 'UNALLOCATED'\nendif"
    elif attr in [ 'ptr', 'ptr_null' ]:
        write = f"if (associated({name})) then\n    {write}\nelse\n    write(u,'(a,1x,a)') '{key}', 'NULL'\nendif"
    if mod != 'coll_ext':
        dumps.append(write)
    item = dict(mod=mod, var=name, key=key, cat=cat, kind=kind, attr=attr, shape=list(shape), path=[ [ 'attr', name ] ],
                expected=vals, new=new)
    if attr == 'alloc_un':
        item['expected'] = 'UNALLOCATED'
    elif attr == 'ptr_null':
        item['expected'] = 'NULL'
    elif attr == 'ptr':
        item.update(expected=target['expected'], new=target['new'], alias=target['key'])
        target['alias'] = key
    items.append(item)
    return item

def addLeaf(fdes, path, tag, shape=()):
    cat, kind, _ = types[tag]
    vals = makeValues(tag, prod(shape), next(seeds))
    new  = makeNewValues(tag, vals)
    if tag == 'c16':
        kind = 8
        vals = [ v[:kind] for v in vals ]
        new  = [ v[:kind] for v in new ]
    fills.append(f'{fdes} = ' + (formatInit(tag, vals, shape) if shape else formatLiteral(tag, vals[0])))
    dumps.append(f"write(u,{fmts[cat]}) '{fdes}', {fdes}")
    item = dict(mod='ftypes', var=fdes, key=fdes, cat=cat, kind=kind, attr='dtleaf', shape=list(shape), path=path,
                expected=vals, new=new)
    items.append(item)
    return item

def wrapStatement(stmt, indent):
    out = []
    for raw in stmt.split('\n'):
        line = ' '*indent + raw
        while len(line) > 120:
            cut = line.rfind(', ', 0, 118)
            out.append(line[:cut+1] + ' &')
            line = ' '*(indent+8) + line[cut+2:]
        out.append(line)
    return out

def writeModule(name, body, private=False, use_c=False, publics=()):
    lines.append(f'module {name}')
    if use_c:
        lines.append('    use, intrinsic :: iso_c_binding')
    lines.append('    implicit none')
    if private:
        lines.append('    private')
        lines.extend(f'    public :: {p}' for p in publics)
    for d in body:
        lines.extend(wrapStatement(d, 4))
    if name == 'coll':
        lines.extend([ 'contains', '    subroutine set_on()', '        on = 1', '    endsubroutine set_on' ])
    lines.append(f'endmodule {name}')
    lines.append('')

def writeDump(name, prefix, body):
    lines.append(f"    subroutine {name}(id) bind(c, name='{name}')")
    lines.append('        integer(c_int), value :: id')
    lines.append('        character(len=64)     :: fname')
    lines.append('        integer               :: u')
    lines.append(f"        write(fname,'(a,i0,a)') '{prefix}_', id, '.txt'")
    lines.append("        open(newunit=u, file=trim(fname), status='replace', action='write')")
    for d in body:
        lines.extend(wrapStatement(d, 8))
    lines.append('        close(u)')
    lines.append(f'    endsubroutine {name}')

for tag in types:
    addVariable(f'm{tag}p', f'{tag}_p', tag, 'param')
    addVariable(f'm{tag}v', f'{tag}_i', tag, 'init')
    addVariable(f'm{tag}v', f'{tag}_n', tag, 'noinit')
    addVariable(f'm{tag}v', f'{tag}_t', tag, 'target')
for tag in [ 'i1', 'i4', 'i8', 'iD', 'r4', 'r8', 'z8', 'l1', 'l4', 'lD', 'c16' ]:
    addVariable(f'm{tag}p', f'{tag}_a1p', tag, 'param'   , (4,))
    addVariable(f'm{tag}v', f'{tag}_a1i', tag, 'init'    , (5,))
    addVariable(f'm{tag}v', f'{tag}_a1n', tag, 'noinit'  , (5,))
    addVariable(f'm{tag}v', f'{tag}_a2n', tag, 'noinit'  , (3,4))
    addVariable(f'm{tag}v', f'{tag}_a3n', tag, 'noinit'  , (2,3,4))
    addVariable(f'm{tag}v', f'{tag}_lb1', tag, 'noinit'  , (5,), lb=[0])
    addVariable(f'm{tag}v', f'{tag}_lb2', tag, 'noinit'  , (3,2), lb=[-1,0])
    addVariable(f'm{tag}v', f'{tag}_l1' , tag, 'alloc'   , (6,))
    addVariable(f'm{tag}v', f'{tag}_l2' , tag, 'alloc'   , (3,2))
    addVariable(f'm{tag}v', f'{tag}_lu' , tag, 'alloc_un', (4,))
    target = addVariable(f'm{tag}v', f'{tag}_rt', tag, 'target', (4,))
    addVariable(f'm{tag}v', f'{tag}_r1' , tag, 'ptr'     , (4,), target=target)
    addVariable(f'm{tag}v', f'{tag}_ru' , tag, 'ptr_null', (4,))
for tag in [ 'i4', 'r8', 'l4', 'c16' ]:
    target = addVariable(f'm{tag}v', f'{tag}_st', tag, 'target')
    addVariable(f'm{tag}v', f'{tag}_sp', tag, 'ptr', target=target)
    addVariable(f'm{tag}v', f'{tag}_su', tag, 'ptr_null')
addVariable('mprotv', 'i4_prot', 'i4', 'init', protected=True)
addVariable('mprotv', 'r8_prot', 'r8', 'init', protected=True)
addVariable('mbindv', 'bc_i4'  , 'i4', 'init', bindc=('integer(c_int)'  , None       , '_c_int'))
addVariable('mbindv', 'bc_r8'  , 'r8', 'init', bindc=('real(c_double)'  , 'F2P_BC_R8', '_c_double'))
addVariable('mbindv', 'bc_l'   , 'l1', 'init', bindc=('logical(c_bool)' , None       , '_c_bool'))

for tag in [ 'i4', 'i8', 'r8', 'l4', 'c16' ]:
    addVariable('fpriv', f'q{tag}_i'  , tag, 'init')
    addVariable('fpriv', f'q{tag}_n'  , tag, 'noinit')
    addVariable('fpriv', f'q{tag}_a2n', tag, 'noinit', (3,4))
    addVariable('fpriv', f'q{tag}_l1' , tag, 'alloc' , (6,))

for name, tag in [ ('on', 'i4'), ('is_on', 'i4'), ('x', 'r8'), ('xx', 'r8'), ('max_x', 'r8'), ('tag', 'i4'), ('coll_v', 'i4') ]:
    addVariable('coll', name, tag, 'init')
for name in [ 'on', 'tag', 'ext' ]:
    addVariable('coll_ext', name, 'i4', 'init')

decls['ftypes'] = [ 'type(t_simple) :: ts', 'type(t_arr) :: tar', 'type(t_nest) :: tn', 'type(t_alloc) :: tal',
                    'type(t_init) :: tin', 'type(t_simple) :: tsa(3)', 'type(t_simple) :: tsa2(2,2)',
                    'type(t_simple), allocatable :: tsl(:)', 'type(t_simple), target :: tst',
                    'type(t_simple), pointer :: tsp => null()' ]
fills.append('allocate(tsl(2))')
fills.append('tsp => tst')
for comp, tag in [ ('i', 'i4'), ('r', 'r8'), ('l', 'lD'), ('c', 'c16'), ('z', 'z8'), ('k8', 'i8'), ('r4', 'r4') ]:
    addLeaf(f'ts%{comp}', [ [ 'attr', 'ts' ], [ 'attr', comp ] ], tag)
addLeaf('tar%ia', [ [ 'attr', 'tar' ], [ 'attr', 'ia' ] ], 'i4', (3,))
addLeaf('tar%ra', [ [ 'attr', 'tar' ], [ 'attr', 'ra' ] ], 'r8', (2,3))
for comp, tag in [ ('i', 'i4'), ('r', 'r8'), ('c', 'c16') ]:
    addLeaf(f'tn%s%{comp}'    , [ [ 'attr', 'tn' ], [ 'attr', 's' ], [ 'attr', comp ] ], tag)
    addLeaf(f'tn%sa(2)%{comp}', [ [ 'attr', 'tn' ], [ 'attr', 'sa' ], [ 'index', [1] ], [ 'attr', comp ] ], tag)
addLeaf('tn%k', [ [ 'attr', 'tn' ], [ 'attr', 'k' ] ], 'i8')
addLeaf('tal%n', [ [ 'attr', 'tal' ], [ 'attr', 'n' ] ], 'i4')
fills.append('allocate(tal%x(4))')
addLeaf('tal%x', [ [ 'attr', 'tal' ], [ 'attr', 'x' ] ], 'r8', (4,))
for i in range(3):
    for comp, tag in [ ('i', 'i4'), ('r', 'r8'), ('l', 'lD') ]:
        addLeaf(f'tsa({i+1})%{comp}', [ [ 'attr', 'tsa' ], [ 'index', [i] ], [ 'attr', comp ] ], tag)
for i in range(2):
    for j in range(2):
        addLeaf(f'tsa2({i+1},{j+1})%i', [ [ 'attr', 'tsa2' ], [ 'index', [j,i] ], [ 'attr', 'i' ] ], 'i4')
for i in range(2):
    addLeaf(f'tsl({i+1})%r', [ [ 'attr', 'tsl' ], [ 'index', [i] ], [ 'attr', 'r' ] ], 'r8')
target = addLeaf('tst%i', [ [ 'attr', 'tst' ], [ 'attr', 'i' ] ], 'i4')
items.append(dict(target, var='tsp%i', key='tsp%i', path=[ [ 'attr', 'tsp' ], [ 'attr', 'i' ] ], alias='tst%i'))
target['alias'] = 'tsp%i'
dumps.append(f"write(u,{fmts['int']}) 'tsp%i', tsp%i")
for comp, tag, v in [ ('i', 'i4', 7), ('r', 'r8', 2.5), ('l', 'lD', True) ]:
    cat, kind, _ = types[tag]
    dumps.append(f"write(u,{fmts[cat]}) 'tin%{comp}', tin%{comp}")
    items.append(dict(mod='ftypes', var=f'tin%{comp}', key=f'tin%{comp}', cat=cat, kind=kind, attr='dtinit', shape=[],
                      path=[ [ 'attr', 'tin' ], [ 'attr', comp ] ], expected=[v], new=makeNewValues(tag, [v])))

writeModule('coll', decls['coll'])
writeModule('coll_ext', decls['coll_ext'])
mods = [ m for m in decls if m.startswith('m') ]
for m in mods:
    writeModule(m, decls[m], use_c=True)
writeModule('fpriv', decls['fpriv'], private=True, publics=[ it['var'] for it in items if it['mod'] == 'fpriv' ])
lines.append('module ftypes')
lines.append('    implicit none')
lines.append(typedefs)
lines.extend(f'    {d}' for d in decls['ftypes'])
lines.append('endmodule ftypes')
lines.append('')

lines.append('module f2p_driver')
lines.extend([ '    use, intrinsic :: iso_c_binding', '    use coll', '    use fpriv', '    use ftypes' ] + [ f'    use {m}' for m in mods ])
lines.append('    implicit none')
lines.append('contains')
lines.append("    subroutine f2p_fill() bind(c, name='f2p_fill')")
for f in fills:
    lines.extend(wrapStatement(f, 8))
lines.append('    endsubroutine f2p_fill')
writeDump('f2p_dump', 'dump', dumps)
lines.append('endmodule f2p_driver')
lines.append('')
lines.append('module f2p_driver_ext')
lines.extend([ '    use, intrinsic :: iso_c_binding', '    use coll_ext', '    implicit none', 'contains' ])
writeDump('f2p_dump_ext', 'dumpext', [ f"write(u,{fmts[it['cat']]}) '{it['key']}', {it['var']}" for it in items if it['mod'] == 'coll_ext' ])
lines.append('endmodule f2p_driver_ext')
lines.append('')

open(join(argv[1], 'f2p_mods.f90'), 'w').write('\n'.join(lines))
open(join(argv[1], 'f2p_dup.f90'), 'w').write(dup)
dump(items, open(join(argv[1], 'expected.json'), 'w'), indent=1)
print(f' {len(items)} items and {len(lines)} lines of Fortran written.')




