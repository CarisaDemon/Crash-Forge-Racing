# Win64 build (CTR_WIN64) only: C_COMPILER_LAUNCHER of ctr_native.
# clang cannot emit a P32 (__ptr32 __uptr = LLVM addrspace(271)) pointer in a static initializer
# ("Unsupported expression in static initializer: addrspacecast"), and the game has hundreds of static tables with
# pointers (data, sdata, menus...). So each C compile runs in three steps:
#   1. clang <same flags> -S -emit-llvm -Xclang -disable-llvm-passes   (front end only; also writes the .d file)
#   2. in type definitions and global variables only:
#        ptr addrspace(271) addrspacecast (ptr X to ptr addrspace(271))  ->  i32 ptrtoint (ptr X to i32)
#        any other ptr addrspace(271)                                   ->  i32   (null -> 0)
#      Same size and alignment, so layouts do not change; code in functions still uses ptr addrspace(271).
#      The back end emits ptrtoint-to-i32 as a 32-bit absolute relocation, exact because the exe lives below 2 GB.
#   3. clang <optimization/codegen flags> -c fixed.ll -o <object>
# Any other command (link, non-C) runs unchanged.
import os, subprocess, sys

P32 = 'ptr addrspace(271)'
CAST = 'addrspacecast ('
TAIL = ' to ' + P32


def fix_casts(line):
    out, pos = [], 0
    while True:
        i = line.find(CAST, pos)
        if i < 0:
            break
        depth, j = 0, i + len(CAST) - 1
        while True:
            if line[j] == '(':
                depth += 1
            elif line[j] == ')':
                depth -= 1
                if depth == 0:
                    break
            j += 1
        inner = line[i + len(CAST):j]
        if not inner.endswith(TAIL) or not inner.startswith('ptr '):
            sys.exit('clang_p32_launcher: unexpected addrspacecast: ' + line[i:j + 1][:200])
        out.append(line[pos:i])
        out.append('ptrtoint (' + fix_casts(inner[:-len(TAIL)]) + ' to i32)')
        pos = j + 1
    out.append(line[pos:])
    return ''.join(out)


def fix_ir(src, dst):
    lines = casts = 0
    with open(src, encoding='utf-8', errors='surrogateescape') as f, \
            open(dst, 'w', encoding='utf-8', errors='surrogateescape', newline='\n') as g:
        for line in f:
            if (line.startswith('%') or line.startswith('@')) and P32 in line:
                casts += line.count(CAST)
                line = fix_casts(line).replace(P32 + ' null', 'i32 0').replace(P32, 'i32')
                lines += 1
            g.write(line)
    return lines, casts


def run(cmd):
    r = subprocess.run(cmd)
    if r.returncode != 0:
        sys.exit(r.returncode)


args = sys.argv[1:]
src = [a for a in args if a.endswith('.c')]
if '-c' not in args or '-o' not in args or len(src) != 1:
    run(args)
    sys.exit(0)
obj = args[args.index('-o') + 1]
ll, fixed = obj + '.p32.ll', obj + '.p32fix.ll'
front = [a for a in args]
front[front.index('-o') + 1] = ll
front = [a for a in front if a != '-c'] + ['-S', '-emit-llvm', '-Xclang', '-disable-llvm-passes']
run(front)
try:
    lines, casts = fix_ir(ll, fixed)
    print('clang_p32_launcher: %d static P32 addresses rewritten (%d global lines)' % (casts, lines), flush=True)
    back, skip = [args[0]], False
    for a in args[1:]:
        if skip:
            skip = False
        elif a in ('-o', '-MF', '-MT', '-MQ', '-include', '-isystem', '-I', '-D', '-U'):
            skip = True
        elif a in src or a in ('-c', '-MD', '-MMD') or a.startswith(('-D', '-I', '-U', '-std=', '-W')):
            pass
        else:
            back.append(a)
    # LLVM cannot lower vectors of P32 pointers (<4 x ptr addrspace(271)>): no auto-vectorization. These flags must
    # come after any -O option, or clang turns the vectorizers back on.
    run(back + ['-fno-vectorize', '-fno-slp-vectorize', '-Wno-unused-command-line-argument', '-c', fixed, '-o', obj])
finally:
    for p in (ll, fixed):
        if os.path.exists(p):
            os.remove(p)
