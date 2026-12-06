# amb.py <sid> : self-made horror ambience + SFX (royalty-free) from the story module's AMB cue list, mixed under the voice.
# Owner 2 Des 2026: jangkrik, hujan, angin, petir, burung hantu, anjing melolong, ayam berkokok, burung pagi, gamelan sayup,
# gong, tepuk tangan... Ambience ~-30 dBFS, accents up to ~-20 dBFS, everything ducked under the narration.
# AMB entries: (kind, start, end_or_None, level_db)   start/end are seconds (use Timing in the story module to compute them).
import sys, os, json, importlib, subprocess
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('TM_BRIGHT', '1')
from film import Timing, ROOT

SR = 48000
rng = np.random.default_rng(11)


def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def norm(x): return x / (np.sqrt(np.mean(x ** 2)) + 1e-9)
def db(v): return 10 ** (v / 20)
def env_ar(n, a, r):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-3)) * np.exp(-t / max(r, 1e-3))


def verb(x, mix=0.3, taps=((0.031, 0.5), (0.067, 0.4), (0.113, 0.3), (0.171, 0.22), (0.251, 0.15), (0.37, 0.1))):
    y = x.copy()
    for d, g in taps:
        k = int(d * SR); y[k:] += x[:-k] * g * mix * 3
    return lp(y, 5000)


def st(x, pan=0.0, width=0.0):
    l = x * np.sqrt(0.5 * (1 - pan)); r = x * np.sqrt(0.5 * (1 + pan))
    if width: r = np.roll(r, int(width * SR))
    return np.stack([l, r], 1)


# ---------------------------------------------------------------- generators (return stereo, roughly unit RMS)
def crickets(n):
    out = np.zeros((n, 2))
    for k in range(5):
        f = rng.uniform(3900, 5200); P = rng.uniform(0.45, 0.95); pulses = rng.integers(3, 6)
        t = np.arange(n) / SR
        car = np.sin(2 * np.pi * f * t)
        e = np.zeros(n)
        start = rng.uniform(0, P)
        while start < n / SR:
            for q in range(pulses):
                a = int((start + q * 0.042) * SR); b = a + int(0.022 * SR)
                if b < n: e[a:b] += np.hanning(b - a)
            start += P * rng.uniform(0.9, 1.1)
        e *= 0.55 + 0.45 * np.sin(2 * np.pi * rng.uniform(0.03, 0.08) * t + rng.uniform(0, 6))
        out += st(car * e, rng.uniform(-0.8, 0.8)) * rng.uniform(0.5, 1.0)
    return norm(out)


def rain(n, heavy=False):
    w = rng.standard_normal((n, 2))
    body = np.stack([bp(w[:, 0], 300, 7000), bp(w[:, 1], 300, 7000)], 1)
    drops = np.zeros((n, 2))
    m = int(n / SR * (220 if heavy else 90))
    idx = rng.integers(0, n - 400, m)
    for i in idx:
        L = rng.integers(40, 300); ch = rng.integers(0, 2)
        drops[i:i + L, ch] += np.hanning(L) * rng.uniform(0.3, 1.0) * np.sin(np.arange(L) * rng.uniform(0.3, 0.9))
    drops = np.stack([bp(drops[:, 0], 900, 5000), bp(drops[:, 1], 900, 5000)], 1)
    t = np.arange(n) / SR
    mod = 0.8 + 0.2 * np.sin(2 * np.pi * 0.07 * t)[:, None]
    return norm(norm(body) * (1.0 if heavy else 0.7) + norm(drops) * 0.6) * mod


def wind(n):
    w = rng.standard_normal((n, 2))
    x = np.stack([bp(w[:, 0], 120, 800), bp(w[:, 1], 140, 900)], 1)
    t = np.arange(n) / SR
    g = (0.35 + 0.65 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.05 * t + 1.3)) ** 2)[:, None]
    return norm(x) * g


def creak(n):
    out = np.zeros((n, 2)); t0 = 0.6
    while t0 < n / SR - 1.5:
        L = int(rng.uniform(0.5, 1.1) * SR); tt = np.arange(L) / SR
        f = rng.uniform(260, 420) * (1 + 0.15 * np.sin(2 * np.pi * 2.5 * tt))
        ph = 2 * np.pi * np.cumsum(f) / SR
        x = np.sign(np.sin(ph)) * 0.4 + np.sin(ph * 2) * 0.3
        x = bp(x * np.hanning(L) * (0.5 + 0.5 * np.sin(2 * np.pi * 23 * tt)), 300, 2500)
        a = int(t0 * SR); out[a:a + L] += st(x, rng.uniform(-0.7, 0.7))
        t0 += rng.uniform(3, 7)
    return norm(out)


def owl(n):
    out = np.zeros((n, 2))
    for k, (dt, L) in enumerate(((0.0, 0.42), (0.75, 0.22), (1.05, 0.5))):
        m = int(L * SR); tt = np.arange(m) / SR
        f = 380 * (1 - 0.06 * tt / L)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.25 * np.sin(4 * np.pi * np.cumsum(f) / SR)
        x *= np.sin(np.pi * tt / L) ** 1.5
        a = int(dt * SR)
        if a + m < n: out[a:a + m] += st(x, -0.4)
    return norm(st(verb(out[:, 0], 0.5), -0.4) + 0 * out)


def howl(n):
    L = min(n, int(3.2 * SR)); tt = np.arange(L) / SR
    f = np.interp(tt, [0, 0.6, 1.8, 3.2], [430, 690, 640, 480]) * (1 + 0.012 * np.sin(2 * np.pi * 5.5 * tt))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph)
    x *= np.minimum(1, tt / 0.4) * np.minimum(1, (3.2 - tt) / 0.9)
    out = np.zeros(n); out[:L] = lp(x, 1800)
    return norm(st(verb(out, 0.7), 0.5))


def rooster(n):
    out = np.zeros(n); t0 = 0.0
    for dur, f0, f1 in ((0.16, 700, 900), (0.16, 760, 980), (0.22, 820, 1050), (0.75, 1000, 720)):
        m = int(dur * SR); tt = np.arange(m) / SR
        f = np.linspace(f0, f1, m) * (1 + 0.02 * np.sin(2 * np.pi * 30 * tt))
        ph = 2 * np.pi * np.cumsum(f) / SR
        x = sum(np.sin(ph * h) / h ** 0.8 for h in range(1, 7))
        x *= np.sin(np.pi * tt / dur) ** 0.6
        a = int(t0 * SR)
        if a + m < n: out[a:a + m] += bp(x, 500, 5000)
        t0 += dur + 0.05
    return norm(st(verb(out, 0.4), 0.3))


def birds(n):
    out = np.zeros((n, 2)); t0 = 0.3
    while t0 < n / SR - 0.5:
        for q in range(rng.integers(2, 6)):
            m = int(rng.uniform(0.05, 0.12) * SR); tt = np.arange(m) / SR
            f = np.linspace(rng.uniform(2500, 4200), rng.uniform(3000, 6000), m)
            x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.hanning(m)
            a = int((t0 + q * 0.13) * SR)
            if a + m < n: out[a:a + m] += st(x, rng.uniform(-0.9, 0.9))
        t0 += rng.uniform(0.8, 2.4)
    return norm(out)


SLENDRO = [293.0, 336.0, 386.0, 444.0, 510.0, 586.0]


def bar(f, L=1.3):
    m = int(L * SR); tt = np.arange(m) / SR
    return sum(a * np.sin(2 * np.pi * f * r * tt) * np.exp(-tt * d) for r, a, d in ((1, 1, 2.2), (2.76, 0.35, 5), (5.4, 0.15, 9))) * np.minimum(1, tt / 0.003)


def gong_snd(L=6.0, f=62.0):
    m = int(L * SR); tt = np.arange(m) / SR
    x = sum(a * np.sin(2 * np.pi * f * r * tt + 0.3 * np.sin(2 * np.pi * 0.8 * tt)) * np.exp(-tt * d)
            for r, a, d in ((1, 1, 0.5), (1.012, 0.8, 0.55), (2.3, 0.3, 1.2), (3.1, 0.15, 2.0), (4.4, 0.08, 3)))
    return x * np.minimum(1, tt / 0.01)


def kendang_hit(lo=True):
    m = int(0.25 * SR); tt = np.arange(m) / SR
    if lo: return np.sin(2 * np.pi * 95 * tt * (1 - 0.3 * tt)) * np.exp(-tt * 14)
    return bp(rng.standard_normal(m), 400, 2500) * np.exp(-tt * 40) * 0.8


def gamelan(n, tempo=1.0, distant=True, kendang=True, seed=3):
    r = np.random.default_rng(seed)
    out = np.zeros(n + 7 * SR)
    beat = 0.42 / tempo
    pattern = [2, 3, 2, 1, 2, 3, 5, 3, 2, 1, 0, 1, 2, 3, 2, 1]
    k = 0; t0 = 0.05
    while t0 < n / SR:
        f = SLENDRO[pattern[k % len(pattern)]]
        a = int(t0 * SR); b = bar(f)
        out[a:a + len(b)] += b * 0.5
        if k % 2 == 0:
            b2 = bar(f * 2, 0.8); out[a:a + len(b2)] += b2 * 0.18
        if kendang and k % 4 in (0, 3):
            h = kendang_hit(k % 4 == 0); out[a:a + len(h)] += h * 0.5
        if k % 16 == 0:
            g = gong_snd(); out[a:a + len(g)] += g * 0.9
        t0 += beat * (1 + r.uniform(-0.02, 0.02)); k += 1
    out = out[:n]
    if distant: out = verb(lp(out, 1800), 0.6)
    return norm(st(out, 0.1, 0.004))


def gong_hit(n):
    out = np.zeros(n); g = gong_snd(6.5, 58); m = min(n, len(g)); out[:m] = g[:m]
    return norm(st(verb(out, 0.3), 0.0, 0.003))


def claps(n, sync=True):
    out = np.zeros((n, 2)); t = 0.05
    while t < n / SR - 0.1:
        for q in range(40 if sync else 6):
            m = int(0.012 * SR); a = int((t + rng.normal(0, 0.012 if sync else 0.08)) * SR)
            if 0 <= a and a + m < n:
                out[a:a + m] += st(bp(rng.standard_normal(m), 900, 4000) * np.hanning(m), rng.uniform(-0.9, 0.9))
        t += 0.32 if sync else 0.25
    return norm(out)


def rattle(n):
    out = np.zeros(n); t = 0.0
    while t < n / SR:
        m = int(0.008 * SR); a = int(t * SR)
        if a + m < n: out[a:a + m] += bp(rng.standard_normal(m), 200, 1800) * np.hanning(m)
        t += rng.uniform(0.03, 0.06)
    return norm(st(out, -0.2))


def thunder(n):
    m = n; tt = np.arange(m) / SR
    crack = hp(rng.standard_normal(m), 900) * np.exp(-tt * 18)
    rum = lp(np.cumsum(rng.standard_normal(m)) * 0.02, 160) * (np.minimum(1, tt / 0.3) * np.exp(-tt * 0.7))
    x = norm(rum) + 0.35 * norm(crack)
    return norm(st(x, 0.0, 0.01))


def rumble(n):
    tt = np.arange(n) / SR
    x = lp(np.cumsum(rng.standard_normal(n)) * 0.02, 120)
    x = norm(x) * np.minimum(1, tt / 1.0) * np.minimum(1, (n / SR - tt) / 1.5)
    deb = bp(rng.standard_normal(n), 300, 2000) * (rng.random(n) < 0.002)
    return norm(st(x + lp(deb, 3000) * 3, 0.0, 0.006))


def whoosh(n):
    tt = np.arange(n) / SR; L = n / SR
    x = bp(rng.standard_normal(n), 300, 3000) * np.sin(np.pi * np.minimum(1, tt / L)) ** 2
    return norm(st(x, 0.3))


def heartbeat(n):
    out = np.zeros(n); t = 0.1
    while t < n / SR - 0.4:
        for dt, a in ((0.0, 1.0), (0.22, 0.7)):
            m = int(0.15 * SR); tt = np.arange(m) / SR; i = int((t + dt) * SR)
            if i + m < n: out[i:i + m] += np.sin(2 * np.pi * 55 * tt) * np.exp(-tt * 22) * a
        t += 0.95
    return norm(st(out))


GEN = dict(crickets=crickets, rain=lambda n: rain(n, False), rain_heavy=lambda n: rain(n, True), wind=wind, creak=creak, owl=owl,
           howl=howl, rooster=rooster, birds=birds, gamelan=lambda n: gamelan(n, 1.0, True), gamelan_near=lambda n: gamelan(n, 1.0, False),
           gamelan_fast=lambda n: gamelan(n, 1.35, False, seed=5), gamelan_slow=lambda n: gamelan(n, 0.7, True, False, seed=7),
           gong=gong_hit, claps=claps, rattle=rattle, thunder=thunder, rumble=rumble, whoosh=whoosh, heartbeat=heartbeat)
ONESHOT = dict(owl=2.0, howl=3.6, rooster=1.8, gong=6.0, thunder=5.0, whoosh=1.2)


def build(sid):
    st_mod = importlib.import_module(sid.split('_')[0])
    T = Timing(sid)
    D = T.dur + 0.5
    n = int(D * SR)
    mix = np.zeros((n, 2))
    for kind, t0, t1, lev in st_mod.amb_cues(T):
        a = int(max(0, t0) * SR)
        L = int(((t1 if t1 is not None else t0 + ONESHOT.get(kind, 3.0)) - t0) * SR)
        L = max(1, min(L, n - a))
        x = GEN[kind](L)[:L]
        fade = min(int(0.8 * SR), L // 3) if t1 is not None else 0
        if fade:
            r = np.linspace(0, 1, fade)[:, None]; x[:fade] *= r; x[-fade:] *= r[::-1]
        mix[a:a + L] += x * db(lev)
    pk = np.abs(mix).max()
    if pk > 0.7: mix = np.tanh(mix / 0.7) * 0.7          # soft-limit stray peaks of the effects
    sf.write(f'{ROOT}/audio/{sid}_amb.wav', mix.astype(np.float32), SR)
    # final mix: voice (-15 LUFS) + drone bed + ambience, both ducked under the voice
    bed = f'{ROOT}/audio/{sid}_bed.wav'
    ins = ['-i', f'{ROOT}/audio/{sid}_raw.wav', '-i', bed, '-i', f'{ROOT}/audio/{sid}_amb.wav']
    fc = ('[0:a]aresample=48000,loudnorm=I=-15:TP=-2:LRA=9,aformat=channel_layouts=stereo,asplit=3[v][sc1][sc2];'
          '[1:a]volume=0.8[b0];[b0][sc1]sidechaincompress=threshold=0.03:ratio=3:attack=80:release=700:makeup=1[b];'
          '[2:a][sc2]sidechaincompress=threshold=0.025:ratio=3.5:attack=60:release=600:makeup=1[am];'
          '[v][b][am]amix=inputs=3:normalize=0:duration=longest,alimiter=limit=0.89,apad')
    subprocess.run(['ffmpeg', '-y', '-v', 'error'] + ins + ['-filter_complex', fc, '-t', f'{T.dur:.3f}', '-ar', '48000', '-c:a', 'aac',
                    '-b:a', '192k', f'{ROOT}/audio/{sid}_final.m4a'], check=True)
    print(sid, 'ambience + mix ok', round(T.dur, 1))


if __name__ == '__main__':
    build(sys.argv[1])
