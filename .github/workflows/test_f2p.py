from ctypes    import CDLL, RTLD_GLOBAL, Structure, _SimpleCData, c_bool, c_double, c_float, c_int, c_int8, c_int16, c_long
from json      import dump, load
from os        import WEXITSTATUS, WIFSIGNALED, WTERMSIG, _exit, chdir, fork, makedirs, remove, waitpid
from os.path   import abspath, exists, join
from re        import findall
from signal    import Signals, alarm
from sys       import argv, stdout
from time      import time
from traceback import format_exc
from numpy     import array, array2string, asarray, ascontiguousarray, bool_, bytes_, complex64, complex128, complexfloating
from numpy     import float32, float64, floating, int8, int16, int32, int64, integer, ndarray, str_
from dl_py2f   import DL_DL

ctypemap = {
             ('int' , 1   ): c_int8,
             ('int' , 2   ): c_int16,
             ('int' , 4   ): c_int,
             ('int' , 8   ): c_long,
             ('int' , None): c_int,
             ('real', 4   ): c_float,
             ('real', 8   ): c_double,
             ('real', None): c_float,
             ('cplx', 4   ): 'COMPLEX4',
             ('cplx', 8   ): 'COMPLEX8',
             ('logi', 1   ): c_bool,
             ('logi', 2   ): c_bool,
             ('logi', 4   ): c_bool,
             ('logi', 8   ): c_bool,
             ('logi', None): c_bool,
             ('char', 1   ): str,
             ('char', 8   ): str,
             ('char', 16  ): str,
           }

dtypemap = {
             ('int' , 1): int8,
             ('int' , 2): int16,
             ('int' , 4): int32,
             ('int' , 8): int64,
             ('real', 4): float32,
             ('real', 8): float64,
             ('cplx', 4): complex64,
             ('cplx', 8): complex128,
             ('logi', 1): bool_,
             ('logi', 2): bool_,
             ('logi', 4): bool_,
             ('logi', 8): bool_,
           }

def readDump(path):
    d = {}
    for line in open(path):
        line = line.rstrip('\n')
        if not line.strip():
            continue
        key, _, rest = line.partition(' ')
        d[key] = findall(r'\|([^|]*)\|', rest) if '|' in rest else rest.split()
    return d

def convertDump(item, toks):
    cat = item['cat']
    if toks in [ [ 'UNALLOCATED' ], [ 'NULL' ] ]:
        return toks[0]
    if cat == 'int':
        return [ int(t) for t in toks ]
    if cat == 'real':
        return [ float(t) for t in toks ]
    if cat == 'cplx':
        f = [ float(t) for t in toks ]
        return [ [ f[i], f[i+1] ] for i in range(0, len(f), 2) ]
    if cat == 'logi':
        return [ t == 'T' for t in toks ]
    return [ t.rstrip() for t in toks ]

def isSame(item, a, b):
    cat    = item['cat']
    single = cat == 'real' and item['kind'] in [ 4, None ] or cat == 'cplx' and item['kind'] == 4
    try:
        if cat == 'int':
            return int(a) == int(b)
        if cat == 'real':
            return float32(a) == float32(b) if single else float(a) == float(b)
        if cat == 'cplx':
            a = complex(*a) if isinstance(a, (list, tuple)) else complex(a)
            b = complex(*b) if isinstance(b, (list, tuple)) else complex(b)
            return complex64(a) == complex64(b) if single else a == b
        if cat == 'logi':
            return bool(a) == bool(b)
        a = a.decode() if isinstance(a, bytes) else str(a)
        b = b.decode() if isinstance(b, bytes) else str(b)
        return a.rstrip(' \x00') == b.rstrip(' \x00')
    except Exception:
        return False

def matchValues(item, got, want):
    if isinstance(got, str) or isinstance(want, str):
        return got == want
    return len(got) == len(want) and all(isSame(item, a, b) for a, b in zip(got, want))

def isRightType(item, v):
    cat = item['cat']
    if cat == 'int':
        return isinstance(v, (int, integer)) and not isinstance(v, (bool, bool_))
    if cat == 'real':
        return isinstance(v, (float, floating))
    if cat == 'cplx':
        return isinstance(v, (complex, complexfloating))
    if cat == 'logi':
        return isinstance(v, (bool, bool_)) or bool(item['shape']) and isinstance(v, integer)
    return isinstance(v, (str, bytes, str_, bytes_))

def toScalar(v):
    if isinstance(v, _SimpleCData):
        return v.value
    if isinstance(v, Structure):
        f = [ getattr(v, n) for n, _ in v._fields_ ]
        return complex(*f[:2]) if len(f) >= 2 else f
    return v

def summariseValue(v):
    try:
        if isinstance(v, ndarray):
            return f'ndarray{v.shape} {v.dtype} {array2string(v.ravel()[:6], threshold=6)}'
        return f'{type(v).__name__} {v!r}'[:120]
    except Exception as e:
        return f'{type(v).__name__} (unprintable: {e})'

def classifyRead(item, got):
    exp = item['expected']
    if exp in [ 'UNALLOCATED', 'NULL' ]:
        if got is None or hasattr(got, 'size') and got.size == 0 or hasattr(got, '__len__') and len(got) == 0:
            return 'PASS', summariseValue(got)
        return 'WRONG', 'returned ' + summariseValue(got)
    if not item['shape']:
        v    = toScalar(got)
        note = ''
        if isinstance(v, ndarray):
            if v.size != 1:
                return 'WRONG', 'returned ' + summariseValue(v)
            v, note = v.ravel()[0], ' (as a 1-element array)'
        if isSame(item, v, exp[0]):
            return ('PASS' if isRightType(item, v) and not note else 'VALUE ONLY'), summariseValue(v) + note
        return 'WRONG', 'returned ' + summariseValue(v)
    pshape = tuple(item['shape'][::-1])
    try:
        arr = asarray(got)
    except Exception as e:
        return 'WRONG', f'asarray failed: {e}; ' + summariseValue(got)
    if arr.dtype == object and arr.size == len(exp):
        arr = array([ toScalar(x) for x in arr.ravel() ], dtype=object).reshape(arr.shape)
    if arr.shape == pshape and matchValues(item, list(arr.ravel(order='C')), exp):
        return ('PASS' if all(isRightType(item, a) for a in arr.ravel()) else 'VALUE ONLY'), summariseValue(arr)
    if arr.size == len(exp):
        for order in [ 'C', 'F' ]:
            if matchValues(item, list(arr.ravel(order=order)), exp):
                if arr.shape == pshape:
                    return 'LAYOUT', f'shape {arr.shape} right but elements in Fortran order instead of transposed'
                return 'SHAPE', f'values right in {order} order but shape {arr.shape} instead of {pshape}'
    return 'WRONG', 'returned ' + summariseValue(arr)

def getEntity(mods, item, nsteps=None):
    obj = getattr(mods, item['mod'].lower())
    for kind, val in item['path'][:nsteps]:
        if kind == 'attr':
            obj = getattr(obj, val.lower())
        else:
            obj = obj[val[0]] if len(val) == 1 else obj[tuple(val)]
    return obj

def makeNewValue(item):
    cat, kind = item['cat'], item['kind']
    vals      = [ complex(*v) for v in item['new'] ] if cat == 'cplx' else item['new']
    if not item['shape']:
        return vals[0]
    if cat == 'char':
        return ascontiguousarray(array([ v.encode() for v in vals ], dtype=f'S{kind}').reshape(item['shape'], order='F').T)
    return ascontiguousarray(array(vals, dtype=dtypemap.get((cat, kind))).reshape(item['shape'], order='F').T)

def makeString(item, extra):
    kind = item['kind']
    vals = [ v.ljust(kind) + extra for v in item['new'] ]
    if not item['shape']:
        return vals[0]
    return ascontiguousarray(array([ v.encode() for v in vals ], dtype=f'S{kind+len(extra)}').reshape(item['shape'], order='F').T)

def dumpAll(tag):
    lib.f2p_dump(tag)
    lib.f2p_dump_ext(tag)
    d = readDump(f'dump_{tag}.txt')
    d.update(readDump(f'dumpext_{tag}.txt'))
    remove(f'dump_{tag}.txt')
    remove(f'dumpext_{tag}.txt')
    return d

def checkWrite(item, before, after):
    key = item['key']
    if item['attr'] == 'param':
        target = 'CONSTANT KEPT' if after.get(key) == before.get(key) else 'CONSTANT CHANGED'
    elif matchValues(item, convertDump(item, after.get(key, [])), item['new']):
        target = 'WRITTEN'
    elif after.get(key) == before.get(key):
        target = 'UNCHANGED'
    else:
        target = f'WRONG {after.get(key)}'
    return target, [ k for k in before if k not in [ key, item.get('alias') ] and after.get(k) != before.get(k) ]

def runCheck(item, mode, out):
    alarm(60)
    r = { 'mode': mode, 'ok': False }
    try:
        mods = dl.modules
        if mode == 'read':
            try:
                r['read'], r['read_detail'] = classifyRead(item, getEntity(mods, item))
            except Exception as e:
                r['read'], r['read_detail'] = 'ERROR', f'{type(e).__name__}: {e}'.strip()[:300]
            try:
                got = dl.getValue(item['var'].lower(), ctypemap[(item['cat'], item['kind'])], tuple(item['shape'][::-1]),
                                  module=item['mod'].lower())
                r['get'], r['get_detail'] = classifyRead(item, got)
            except Exception as e:
                r['get'], r['get_detail'] = 'ERROR', f'{type(e).__name__}: {e}'.strip()[:300]
            r['ok'] = r['read'] == 'PASS' and r['get'] == 'PASS'
        else:
            try:
                if mode == 'inplace':
                    getEntity(mods, item)[...] = makeNewValue(item)
                else:
                    value = makeNewValue(item) if mode == 'setattr' else makeString(item, 'XYZ' if mode == 'overlong' else '   ')
                    setattr(getEntity(mods, item, -1), item['path'][-1][1].lower(), value)
                r['call'] = 'OK'
            except Exception as e:
                r['call'] = f'{type(e).__name__}: {e}'.strip()[:300]
            r['target'], r['clobbered'] = checkWrite(item, baseline, dumpAll(1))
            if item['attr'] == 'param':
                ok = 'DL_PY2F ERROR' in r['call'] and r['target'] == 'CONSTANT KEPT'
            elif mode == 'overlong':
                ok = 'DL_PY2F ERROR' in r['call'] and r['target'] == 'UNCHANGED'
            else:
                ok = r['call'] == 'OK' and r['target'] == 'WRITTEN'
            r['ok'] = ok and not r['clobbered']
    except Exception:
        r['fatal'] = format_exc()[-600:]
    dump(r, open(out, 'w'))

def toStrings(v):
    return [ (s.decode() if isinstance(s, bytes) else str(s)).rstrip() for s in ([ v ] if isinstance(v, (str, bytes)) else v) ]

def runTwoLibraries(out):
    alarm(60)
    r = { 'mode': 'two libraries', 'failures': [] }
    try:
        CDLL(join(build, 'libother.so'), RTLD_GLOBAL)
        owner                  = DL_DL(join(build, 'libowner.so'))
        owner.moddir           = join(build, 'mod_owner')
        owner.dup_set.argtypes = [ c_int ]
        m                      = owner.modules.dup
        if [ m.x, m.tv.n ] != [ 7, 5 ]:
            r['failures'].append(f'x and tv%n read as {[ m.x, m.tv.n ]} instead of [7, 5]')
        owner.dup_set(42)
        if [ m.x, m.tv.n, m.d, m.tv.dt ] != [ 42, 42, 42.0, 42.0 ]:
            r['failures'].append(f'x, tv%n, d, and tv%dt read as {[ m.x, m.tv.n, m.d, m.tv.dt ]} after dup_set(42)')
        m.x    = 99
        m.tv.n = 77
        if [ owner.dup_getx(), owner.dup_gettvn() ] != [ 99, 77 ]:
            r['failures'].append(f'Fortran holds x and tv%n as {[ owner.dup_getx(), owner.dup_gettvn() ]} instead of [99, 77]')
        for obj, name, long, blanks, short in [ (m   , 's'    , 'NVEXX'            , 'NVT  '            , 'NV'),
                                                (m.tv, 'ens'  , 'NVEXX'            , 'NVT  '            , 'NV'),
                                                (m   , 'names', [ 'ab', 'toolong' ], [ 'ijkl  ', 'mnop' ], [ 'x', 'y' ]),
                                                (m.tv, 'tags' , [ 'ab', 'toolong' ], [ 'ijkl  ', 'mnop' ], [ 'x', 'y' ]) ]:
            start = toStrings(getattr(obj, name))
            try:
                setattr(obj, name, long)
                r['failures'].append(f'{name}={long} accepted')
            except Exception as e:
                if 'DL_PY2F ERROR' not in str(e):
                    r['failures'].append(f'{name}={long} raised {type(e).__name__}: {e}')
            if toStrings(getattr(obj, name)) != start:
                r['failures'].append(f'{name}={long} changed {start} to {toStrings(getattr(obj, name))}')
            for value in [ blanks, short ]:
                setattr(obj, name, value)
                if toStrings(getattr(obj, name)) != toStrings(value):
                    r['failures'].append(f'{name}={value} read back as {toStrings(getattr(obj, name))}')
    except Exception:
        r['failures'].append(format_exc()[-600:])
    r['ok'] = not r['failures']
    dump(r, open(out, 'w'))

def forkCheck(out, check, *args):
    stdout.flush()
    pid = fork()
    if pid == 0:
        try:
            check(*args, out)
        finally:
            _exit(0)
    _, status = waitpid(pid, 0)
    if exists(out):
        return load(open(out))
    return { 'ok': False, 'crash': Signals(WTERMSIG(status)).name if WIFSIGNALED(status) else f'exit {WEXITSTATUS(status)}' }

t0    = time()
build = abspath(argv[1])
items = load(open(join(build, 'expected.json')))
chdir(build)
makedirs('res', exist_ok=True)
lib = CDLL(join(build, 'libf2p.so'), RTLD_GLOBAL)
dl  = DL_DL(join(build, 'libf2p.so'))
lib.f2p_fill()
baseline  = dumpAll(0)
dl.moddir = join(build, 'mod')
t1 = time()
try:
    nmodules = len([ getattr(dl.modules, m).keys() for m in dl.modules.keys() if not m.startswith('_') ])
    print(f' {nmodules} modules parsed in {time()-t1:.2f} s.')
except Exception as e:
    print(f' Modules not parsed before the checks: {type(e).__name__}: {e}')

failed  = set()
nchecks = 0
for idx, it in enumerate(items):
    if not matchValues(it, convertDump(it, baseline.get(it['key'], [])), it['expected']):
        print(f' FAIL {it["mod"]}:{it["key"]} f2p_fill: Fortran holds {baseline.get(it["key"])}')
        failed.add(idx)
    modes = [ 'read' ]
    if it['attr'] not in [ 'alloc_un', 'ptr_null' ]:
        modes += [ 'setattr' ]
        if it['shape'] and it['attr'] != 'param':
            modes += [ 'inplace' ]
        if it['cat'] == 'char' and it['attr'] != 'param':
            modes += [ 'overlong', 'blanks' ]
    for mode in modes:
        r = forkCheck(f'res/{idx}_{mode}.json', runCheck, it, mode)
        nchecks += 1
        if not r['ok']:
            failed.add(idx)
            print(f' FAIL {it["mod"]}:{it["key"]} {mode}: ' + str({ k: v for k, v in r.items() if k not in [ 'mode', 'ok' ] }))

r = forkCheck('res/two_libraries.json', runTwoLibraries)
if not r['ok']:
    print(' FAIL dup two libraries: ' + str(r.get('failures') or r))

print(f'\n {len(items)-len(failed)} of {len(items)} items passed in {nchecks} checks, the two-library case {"passed" if r["ok"] else "failed"}, {time()-t0:.1f} s.')
if failed or not r['ok']:
    raise RuntimeError(' >>> ERROR: The Fortran-to-Python test failed.')




