"""Rewrite the patcher's driveOrder.txt so Phantasy Star IV sits nearer the centre of the disc.

On the Japanese disc its program data is the very last thing on the disc, 90,000 sectors from its own music.
It loads constantly while streaming music, so a CD-R that reads badly there gives minutes of loading and broken music.
Here every game's program data comes first, Phantasy Star IV's data sits in the middle of its music, and the other
games' music (which only streams) goes last."""
SPLIT = 'PS4\\PS4S9BL.ADP'                                                                  # PS IV's data goes right after this file

def reorder(text):
    L = [l.split(',') for l in text.split()]
    dirs = [x for x in L if x[2] == '-1']; F = [x[0] for x in L if x[2] != '-1']
    mus = lambda n, g: n.startswith(g + '\\') and n.endswith('.ADP') and not n.split('\\')[1].startswith('SE')
    base = [n for n in F if '\\' not in n]; G = ('PS1', 'PS2', 'PS3', 'PS4')
    data = [n for n in F if '\\' in n and not any(mus(n, g) for g in G)]
    p4 = [n for n in data if n.startswith('PS4')]; rest = [n for n in data if n not in p4]
    m4 = [n for n in F if mus(n, 'PS4')]
    first = ['PS4\\PS4SAC.ADP']; m4 = first + [n for n in m4 if n not in first]          # the title music
    a = m4[:m4.index(SPLIT) + 1]                                                          # about half of the music, by size
    O = base + rest + a + p4 + [n for n in m4 if n not in a] + [n for g in G[:3] for n in F if mus(n, g)]
    assert sorted(O) == sorted(F)
    return '\r\n'.join([','.join(d) for d in dirs] + ['%s,%d,0' % (n, len(dirs) + k) for k, n in enumerate(O)]) + '\r\n'
