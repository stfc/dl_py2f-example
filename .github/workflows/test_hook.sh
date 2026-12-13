#!/bin/bash

set -e -o pipefail

B=example/build
A=$B/lib/libmy_app.so
C=$B/lib/libmy_code.so

nm -D --defined-only $A | grep -i -E ' T my_hook_*$' > /dev/null || { echo "FAIL: libmy_app.so does not export my_hook"; exit 1; }
nm -D -u $C | grep -i -E ' U my_hook_*$' > /dev/null || { echo "FAIL: libmy_code.so does not leave my_hook undefined"; exit 1; }
readelf -rW $C | grep -i my_hook | grep -E 'JUMP_SLOT|GLOB_DAT' > /dev/null || { echo "FAIL: libmy_code.so binds my_hook inside itself"; exit 1; }
readelf -d $A | grep NEEDED | grep libmy_code.so > /dev/null || { echo "FAIL: libmy_app.so does not link libmy_code.so"; exit 1; }

$B/hook/my_program | tee $B/my_program.log
n=$(grep -c 'The dummy subroutine ran' $B/my_program.log || true)
[ "$n" = 4 ] || { echo "FAIL: my_program ran the dummy subroutine $n times instead of 4"; exit 1; }

rm -f $B/ld_debug.*
LD_DEBUG=bindings LD_DEBUG_OUTPUT=$B/ld_debug python3 hook_script.py | tee $B/hook_script.log
grep -h -i 'my_hook' $B/ld_debug.* | grep 'libmy_code.so' | grep 'to .*libmy_app.so' > /dev/null || { echo "FAIL: my_hook of libmy_code.so is not bound to libmy_app.so"; exit 1; }
! grep -q 'The dummy subroutine ran' $B/hook_script.log || { echo "FAIL: the dummy subroutine ran under Python"; exit 1; }

if python3 -c 'from example.hook import MyApp, run
def callback(*args) -> int:
    raise RuntimeError("injected")
run(MyApp([[1.0, 0.0, 0.0]], 2, 0.1, callback))' > $B/hook_fail.log 2>&1; then
    echo "FAIL: a failing callback did not stop the run"; exit 1
fi
grep -q 'my_app_run returned' $B/hook_fail.log || { echo "FAIL: a failing callback did not reach my_app_run"; cat $B/hook_fail.log; exit 1; }

echo "PASSED: hook test"

