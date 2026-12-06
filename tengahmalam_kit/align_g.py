# align_g.py <sid> <chunkdir> : word timings for Gemini TTS chunks (no speech marks) + storytelling pause caps.
# Silences are aligned to the script's punctuation by a monotonic DP in "speech time"; words between anchors are spread
# by syllable count. Pauses are capped (sentence SENT, comma COMMA, after the hook line HOOK) and chunks joined with JOIN.
# Output: audio/<sid>_raw.wav (48 kHz mono) + audio/<sid>_words.json (same format as tts_w.py).
import sys, json, re, subprocess, os
import numpy as np, wave

sid, cdir = sys.argv[1], sys.argv[2]
SENT, ELL, COMMA, HOOK, JOIN, LEAD = 0.62, 0.75, 0.32, 0.95, 0.62, 0.05
SR = 48000
raw = [l.strip() for l in open(f'naskah/{sid}.txt') if l.strip()]
lines, spk = [], []
for l in raw:
    if '|' in l: s, t = l.split('|', 1); spk.append(s.strip()); lines.append(t.strip())
    else: spk.append(''); lines.append(l)
meta = json.load(open(f'{cdir}/chunks.json'))['chunks']


def syl(w):
    return max(1, len(re.findall(r'[aiueo]+', w.lower())))


def load(path):
    pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
    return np.frombuffer(pcm, np.int16).copy()


def silences(a, thr=-40, minrun=0.2):
    win = SR // 100; n = len(a) // win
    rms = np.sqrt((a[:n * win].astype(np.float32).reshape(n, win) ** 2).mean(1) + 1e-9)
    sil = 20 * np.log10(rms / 32768 + 1e-12) < thr
    runs, i = [], 0
    while i < n:
        if sil[i]:
            j = i
            while j < n and sil[j]: j += 1
            if (j - i) * win / SR >= minrun: runs.append((i * win / SR, j * win / SR))
            i = j
        else: i += 1
    return runs


def nuclei(a, t0, t1):
    """syllable nuclei (vowel energy peaks) between t0 and t1: band 300-2500 Hz envelope, smoothed, local maxima with dips."""
    from scipy.signal import butter, sosfiltfilt, find_peaks
    x = a[int(t0 * SR):int(t1 * SR)].astype(np.float32)
    if len(x) < SR // 10: return np.array([])
    y = sosfiltfilt(butter(4, [300, 2500], 'band', fs=SR, output='sos'), x)
    hop = SR // 200
    e = np.sqrt(np.convolve(y ** 2, np.ones(hop * 4) / (hop * 4), 'same')[::hop] + 1e-6)
    db_ = 20 * np.log10(e / 32768 + 1e-9)
    k = np.hanning(9); db_ = np.convolve(db_, k / k.sum(), 'same')
    pk, _ = find_peaks(db_, prominence=2.5, distance=14, height=db_.max() - 28)
    return t0 + pk / 200.0


USE_NUC = True
out_audio, out_words, t_off = [], [], 0.0
for ci, ch in enumerate(meta):
    a = load(ch['wav']); dur = len(a) / SR
    W = []
    for li in ch['lines']:
        for w in lines[li].split(): W.append(dict(w=w, li=li))
    runs = silences(a)
    lead = runs[0][1] if runs and runs[0][0] <= 0.02 else 0.0
    tail = runs[-1][0] if runs and runs[-1][1] >= dur - 0.02 else dur
    gaps = [(s, e) for s, e in runs if s > lead + 0.01 and e < tail - 0.01]
    # speech-time positions
    speech_total = (tail - lead) - sum(e - s for s, e in gaps)
    gpos, acc, prev = [], 0.0, lead
    for s, e in gaps:
        acc += s - prev; gpos.append(acc); prev = e
    sy = np.array([syl(x['w']) for x in W], float)
    rate = speech_total / sy.sum()
    cum = np.cumsum(sy) * rate                       # speech time at the end of word j
    nuc = nuclei(a, lead, tail)
    if USE_NUC and len(nuc) > 20:                    # positions in (scaled) syllable units instead of seconds
        scale = sy.sum() / len(nuc)
        gpos = [np.searchsorted(nuc, s) * scale * rate for s, e in gaps]
    def btype(j):
        w = W[j]['w']
        if j + 1 < len(W) and W[j + 1]['li'] != W[j]['li']: return 'L'
        if re.search(r'(\.\.\.|…)["”]?$', w): return 'E'
        if re.search(r'[.!?]["”]?$', w): return 'S'
        if re.search(r'[,;:]$', w): return 'C'
        return 'N'
    B = list(range(len(W) - 1)); bt = [btype(j) for j in B]; bpos = [cum[j] for j in B]
    PEN_B = {'L': 1.5, 'E': 0.8, 'S': 0.8, 'C': 0.05, 'N': 0.0}     # cost of a boundary WITHOUT a pause
    PEN_M = {'L': 0.0, 'E': 0.0, 'S': 0.0, 'C': 0.15, 'N': 0.9}     # cost of putting a pause on this boundary
    M, N = len(gaps), len(B)
    INF = 1e9
    D = np.full((M + 1, N + 1), INF); P = np.zeros((M + 1, N + 1), np.int8)
    D[0, 0] = 0
    for i in range(M + 1):
        for j in range(N + 1):
            if i == 0 and j == 0: continue
            best, mv = INF, 0
            if i > 0 and j > 0:
                dg = gaps[i - 1][1] - gaps[i - 1][0]; ty = bt[j - 1]
                if ty == 'L': tc = 0.0 if dg >= 0.6 else 0.6
                elif ty in 'ES': tc = 0.0 if dg >= 0.45 else 0.25
                elif ty == 'C': tc = 0.1 if dg < 0.6 else 1.2
                else: tc = 0.9 + (2.0 if dg >= 0.5 else 0.0)
                c = D[i - 1, j - 1] + max(0.0, abs(gpos[i - 1] - bpos[j - 1]) - 1.5) * 1.5 + tc
                if c < best: best, mv = c, 1
            if i > 0:
                c = D[i - 1, j] + 0.7 + (gaps[i - 1][1] - gaps[i - 1][0]) * 1.5          # pause inside a word: unlikely
                if c < best: best, mv = c, 2
            if j > 0:
                c = D[i, j - 1] + PEN_B[bt[j - 1]]
                if c < best: best, mv = c, 3
            D[i, j], P[i, j] = best, mv
    i, j, match = M, N, {}
    while i > 0 or j > 0:
        mv = P[i, j]
        if mv == 1: match[j - 1] = i - 1; i -= 1; j -= 1
        elif mv == 2: i -= 1
        else: j -= 1
    fp = f'{cdir}/{ci:02d}.forced.json'
    if os.path.exists(fp):          # exact anchors from per-piece transcription (seg_asr.py) override the DP at long pauses
        forced = {int(g_): int(w_) for g_, w_ in json.load(open(fp)).items() if int(w_) < len(W) - 1}
        fg = sorted(forced)
        keep = {}
        for j_, m_ in match.items():
            if m_ in forced: continue
            lo = max([g_ for g_ in fg if g_ < m_], default=None); hi = min([g_ for g_ in fg if g_ > m_], default=None)
            if (lo is None or forced[lo] < j_) and (hi is None or j_ < forced[hi]): keep[j_] = m_
        for g_, w_ in forced.items(): keep[w_] = g_
        match = keep
        print(f'  chunk {ci}: {len(forced)} transcription anchors')
    # anchors: word index -> (end time, next start)
    anchors = [(-1, lead, lead)] + sorted((j, gaps[m][0], gaps[m][1]) for j, m in match.items()) + [(len(W) - 1, tail, tail)]
    for (j0, _, s0), (j1, e1, _) in zip(anchors, anchors[1:]):
        ws = list(range(j0 + 1, j1 + 1))
        if not ws: continue
        tot = sum(sy[k] for k in ws)
        nn = nuc[(nuc > s0) & (nuc < e1)] if USE_NUC else []
        if len(nn) >= 2:
            K = len(nn)
            xs = [0.0] + [(i + 0.5) * tot / K for i in range(K)] + [tot]
            ys = [s0] + list(nn) + [e1]
            tmap = lambda q: float(np.interp(q, xs, ys))
        else:
            tmap = lambda q: s0 + (e1 - s0) * q / tot
        q = 0.0
        for k in ws:
            ts_, te_ = tmap(q), tmap(q + sy[k])
            W[k]['s'], W[k]['e'] = ts_, ts_ + (te_ - ts_) * 0.94; q += sy[k]
    # cap pauses inside this chunk
    pieces, cur, edits = [], lead, []
    for j, m in sorted(match.items()):
        s, e = gaps[m]
        kind = bt[j]
        cap = HOOK if (W[j]['li'] == 0 and kind == 'L') else ELL if kind == 'E' else SENT if kind in ('S', 'L') else COMMA
        new = min(e - s, cap)
        edits.append((s, e, new))
    seg, prev = [], lead
    for s, e, new in edits:
        seg.append(a[int(prev * SR):int(s * SR)])
        keep = new / 2
        seg.append(a[int(s * SR):int((s + keep) * SR)]); seg.append(a[int((e - keep) * SR):int(e * SR)])
        prev = e
    seg.append(a[int(prev * SR):int(tail * SR)])
    def remap(t):
        o = t - lead
        for s, e, new in edits:
            if t >= e: o += new - (e - s)
            elif t > s: o += (t - s) * (new / (e - s)) - (t - s)
        return o
    if ci == 0: out_audio.append(np.zeros(int(LEAD * SR), np.int16)); t_off = LEAD
    for w in W:
        out_words.append(dict(w=w['w'], s=round(remap(w['s']) + t_off, 3), e=round(remap(w['e']) + t_off, 3)))
    body = np.concatenate(seg)
    out_audio.append(body)
    t_off += len(body) / SR
    if ci < len(meta) - 1:
        out_audio.append(np.zeros(int(JOIN * SR), np.int16)); t_off += JOIN
    longp = [(gaps[m][1] - gaps[m][0], bt[j]) for j, m in match.items()]
    big = [k for d_, k in longp if d_ >= 0.8]
    print(f'chunk {ci}: {len(W)} words, {M} pauses ({len(match)} matched), nuclei {len(nuc)} vs syl {int(sy.sum())}; pauses>=0.8s on L/E/S: {sum(k in "LES" for k in big)}/{len(big)}; {dur:.1f}s -> {len(body) / SR:.1f}s')
o = np.concatenate(out_audio + [np.zeros(int(0.3 * SR), np.int16)])
with wave.open(f'audio/{sid}_raw.wav', 'wb') as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes(o.tobytes())
json.dump({'lines': lines, 'speakers': spk, 'words': out_words}, open(f'audio/{sid}_words.json', 'w'), ensure_ascii=False, indent=0)
print('total %.1fs (%.2f min), %d words' % (len(o) / SR, len(o) / SR / 60, len(out_words)))
