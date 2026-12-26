cd /home/claude/emu/b; I=$(ninja -t compdb | python3 -c "
import json,sys,shlex
t=sys.stdin.read(); t=t[t.index('['):]
for e in json.loads(t):
    if e['file'].endswith('sys/saturn.cpp') and e['command'].startswith('/usr/bin/clang++'):
        c=shlex.split(e['command']); o=[]
        for x in c[1:]:
            if (x.startswith(('-D','-I','-m','-std','-O')) and x not in('-MD','-MT','-MF') and 'VERSION' not in x) or (x.startswith('/') and o and o[-1]=='-isystem') or x=='-isystem': o.append(x)
        print(' '.join(o)); break")
A=$(find . -name "*.a" | grep -v ymir-core.a); clang++ $I -DYmir_VERSION='"0"' -DYmir_VERSION_BUILD='""' -DYmir_VERSION_PRERELEASE='""' -DYmir_VERSION_MAJOR=0 -DYmir_VERSION_MINOR=4 -DYmir_VERSION_PATCH=4 ../rig.cpp -o ../rig libs/ymir-core/libymir-core.a $A $A -lpthread -ldl 2>&1 | grep -E "error|undefined" | head -20
