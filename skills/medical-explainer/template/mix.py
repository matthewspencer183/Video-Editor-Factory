import sys, json, numpy as np, soundfile as sf
sys.path.insert(0, '../../core/audio')
import sfx
from sfx import SR, add, t_, env_exp, noise, bp, lp, hp, norm
from scipy.signal import resample_poly
ev = json.load(open('events.json')); DUR = ev['dur']; evs = ev['ev']
dur = json.load(open('voice/dur.json')); lines = json.load(open('lines.json'))
buf = np.zeros((int(DUR * SR) + SR, 2))
# voice (stereo dual-mono), starts mirror index.html: 0.5 s then +dur+0.35
t = 0.5; vstarts = []
for l in lines:
    y, sr = sf.read(f"voice/{l['id']}.wav"); y = resample_poly(y, SR, sr)
    add(buf, y * 1.0, t, 1.0); vstarts.append((t, t + len(y) / SR)); t += dur[l['id']] + 0.35
def mono(x): return x
def tone(f, d, v=.5, dec=.15):
    return np.sin(2 * np.pi * f * t_(d)) * env_exp(d, dec) * v
def swoop(f0, f1, d, v=.4):
    tt = t_(d); f = f0 + (f1 - f0) * (tt / d) ** 2; return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.hanning(len(tt)) * v
def sparkle(v=.4):
    out = np.zeros(int(.7 * SR))
    for i, f in enumerate([2093, 2637, 3136, 3951]): out[: int(.5 * SR)] += tone(f, .5, v * .5, .12)[: int(.5 * SR)] if False else 0
    y = np.zeros(int(.8 * SR))
    for i, f in enumerate([1568, 2093, 2637, 3136]): z = tone(f, .35, v, .1); y[int(i * .07 * SR): int(i * .07 * SR) + len(z)] += z
    return y
def mx(*a):
    n=max(len(x) for x in a); o=np.zeros(n)
    for x in a: o[:len(x)]+=x
    return o
def sfx_for(e):
    ty, g = e['type'], e.get('g', 1)
    if ty == 'pop': return sfx.pop(.9) * g
    if ty == 'whoosh': return sfx.whoosh(.35, .7) * g
    if ty == 'thud': return sfx.thump(1.1, 80) * g
    if ty == 'ding': return sfx.ding(.7)
    if ty == 'wrong': return mx(tone(196, .22, .5, .12), tone(147, .3, .5, .15))
    if ty == 'down': return swoop(500, 160, .6, .35)
    if ty == 'rewind': return mx(swoop(220, 900, .45, .3), bp(noise(.45), 1500, 5000) * np.hanning(int(.45 * SR)) * .12)
    if ty == 'screw': return sum(sfx.click(1.3 + .1 * i, .4)[: int(.08 * SR)].tolist() + [0] * 0 for i in range(0)) if False else bp(noise(.9), 2000, 6000) * (0.5 + .5 * np.sin(2 * np.pi * 14 * t_(.9))) * .15 * np.hanning(int(.9 * SR))
    if ty == 'grow': return swoop(200, 700, 2.8, .12) * 1.0
    if ty == 'glint': return mx(tone(3136, .5, .3, .15), tone(4186, .4, .2, .1))
    if ty == 'sparkle': return sparkle(.35)
    if ty == 'confetti': return bp(noise(.8), 3000, 9000) * np.hanning(int(.8 * SR)) * .35
    if ty == 'tada': return sum(np.pad(tone(f, .6, .35, .25), (int(i * .09 * SR), 0))[: int(1.0 * SR)] if False else 0 for i, f in enumerate([523, 659, 784, 1047]))
    return None
for e in evs:
    x = sfx_for(e)
    if x is None or isinstance(x, int): continue
    # duck sfx under the voice a little
    gain = .55
    for a, b in vstarts:
        if a - .05 < e['t'] < b: gain = .32
    add(buf, norm(x, .8) * gain, e['t'], 1.0)
# tada arpeggio
for i, f in enumerate([523, 659, 784, 1047]):
    for ev_ in evs:
        if ev_['type'] == 'tada': add(buf, tone(f, .8, .5, .3), ev_['t'] + .15 + i * .1, .35)
buf = sfx.limit(buf, .9) if hasattr(sfx, 'limit') else buf
sf.write('mix.wav', buf[: int(DUR * SR)], SR, subtype='PCM_16'); print('mix', DUR)
