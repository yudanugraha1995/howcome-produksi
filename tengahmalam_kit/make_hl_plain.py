# make_hl_plain.py <sid> <name> : FINAL Short style (owner 6 Des 2026): "gaya siluet paling awal" (make_hl.py look:
# Oswald header, Bangers yellow/white title, white flash + whoosh on cuts) WITHOUT subtitles and WITHOUT border lines,
# bigger picture, tightened cuts (segs2), ending = whispered question -> shouted "CERITA LENGKAPNYA... DI YOUTUBE TENGAH MALAM!"
# (ElevenLabs Dhawa, audio/cta/*_boom.mp3) with the YouTube card.
import sys, os, subprocess
os.environ.setdefault('TM_BRIGHT', '1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image, ImageDraw
from film import load, Timing, ROOT, FPS
from make_hl import SPEC, font, ctext, top_layer, end_layer, over, W, H

PY, PH = 560, 1000
SR = 48000


def q_layer(q):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = font('Montserrat-Black.ttf', 74); lines = ['']
    for w in q.split():
        t = (lines[-1] + ' ' + w).strip()
        if d.textlength(t, font=f) > W - 140 and lines[-1]: lines.append(w)
        else: lines[-1] = t
    y = 860 - len(lines) * 46
    for ln in lines: ctext(d, y, ln, f, (255, 255, 255), 8); y += 92
    return np.array(im)


# owner 6 Des: kalimat ajakan subscribe diganti-ganti per Short (rotasi). Semua aman untuk aturan YouTube (tanpa imbalan/janji palsu).
SUB_LINES = [
    ['SUBSCRIBE KALAU KALIAN', 'SAYANG ORANG TUA KALIAN'],
    ['SUBSCRIBE KALAU KALIAN MASIH', 'PERCAYA PAMALI DARI ORANG TUA'],
    ['SUBSCRIBE KALAU DULU KALIAN JUGA', 'DILARANG KELUAR WAKTU MAGHRIB'],
    ['SUBSCRIBE UNTUK ORANG TUA', 'YANG SELALU MENDOAKAN KITA'],
    ['SUBSCRIBE KALAU NENEK KALIAN JUGA', 'PUNYA CERITA SEPERTI INI'],
    ['SUBSCRIBE KALAU KALIAN', 'NONTON INI TENGAH MALAM'],
]
SUB_IDX = 0


def sub_cta_layer(txt=None):
    """owner 6 Des: permanent line at the bottom + white heart (drawn, no emoji font needed)."""
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = font('Montserrat-Black.ttf', 34); lines = SUB_LINES[SUB_IDX % len(SUB_LINES)]
    y = 1720
    for k, ln in enumerate(lines):
        lw = d.textlength(ln, font=f) + (52 if k == len(lines) - 1 else 0)
        x = (W - lw) / 2
        d.text((x, y), ln, font=f, fill=(255, 255, 255), stroke_width=4, stroke_fill=(0, 0, 0))
        if k == len(lines) - 1:   # white heart after the last word
            hx, hy, s = x + d.textlength(ln, font=f) + 28, y + 23, 19
            pts = [(hx + s * 16 * np.sin(a) ** 3 / 16, hy - s * (13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a)) / 16) for a in np.linspace(0, 2 * np.pi, 60)]
            d.polygon(pts, fill=(255, 255, 255), outline=(0, 0, 0), width=4)
        y += 44
    return np.array(im)


SUBL = None


def compose(fr, top):
    cw = int(1080 * W / PH); x0 = (1920 - cw) // 2
    fg = cv2.resize(fr[:, x0:x0 + cw], (W, PH), interpolation=cv2.INTER_AREA)
    bg = cv2.resize(fr, (int(1920 * H / 1080), H))[:, (int(1920 * H / 1080) - W) // 2:][:, :W]
    bg = cv2.resize(cv2.GaussianBlur(cv2.resize(bg, (W // 8, H // 8)), (0, 0), 3), (W, H))
    bg = (bg * 0.42).astype(np.uint8)
    # soft edges instead of a border line
    m = np.ones((PH, 1), np.float32); e = 40
    m[:e, 0] = np.linspace(0, 1, e); m[-e:, 0] = np.linspace(1, 0, e); m = m[..., None]
    bg[PY:PY + PH] = (fg * m + bg[PY:PY + PH] * (1 - m)).astype(np.uint8)
    over(bg, top)
    global SUBL
    if SUBL is None: SUBL = sub_cta_layer()
    over(bg, SUBL)
    return bg


def main(sid, name):
    rd = lambda p: np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                                                capture_output=True).stdout, np.float32).reshape(-1, 2)
    global SUB_IDX, SUBL
    SUB_IDX = int(''.join(ch for ch in name if ch.isdigit()) or 0) - 1; SUBL = None   # hl01 -> line 0, hl02 -> line 1, ...
    sp = SPEC[sid]; S = sp['shorts'][name]; T = Timing(sid); film = load(sid)
    from engine import Canvas
    c = Canvas(1920, 1080)
    segs = []
    for sg in S['segs2']:
        ws = [w for w, k in zip(T.words, T.wline) if k == sg[0]]
        i0 = sg[1] if len(sg) > 1 else 0; i1 = sg[2] if len(sg) > 2 else len(ws) - 1
        segs.append((max(0.0, ws[i0]['s'] - 0.12), ws[i1]['e'] + 0.28))
    raw = rd(f'{ROOT}/audio/{sid}_final.m4a'); bed = rd(f'{ROOT}/audio/{sid}_bed.wav')
    cta = rd(f'{ROOT}/audio/cta/' + S['boom'][0]); hit = S['boom'][1]
    import amb
    parts, joins, t = [], [], 0.0
    for a, b in segs:
        x = raw[int(a * SR):int(b * SR)].copy(); f = int(0.04 * SR)
        x[:f] *= np.linspace(0, 1, f)[:, None]; x[-f:] *= np.linspace(1, 0, f)[:, None]
        parts.append(x); joins.append(t); t += len(x) / SR
    voice = np.concatenate(parts); NE = int((len(cta) / SR + 0.9) * SR)
    tail = bed[int(segs[-1][1] * SR):int(segs[-1][1] * SR) + NE].copy()
    tail = np.pad(tail, ((0, NE - len(tail)), (0, 0))) * np.linspace(1, 0, NE)[:, None] ** 1.5
    mix = np.concatenate([voice, tail]); n = len(mix)
    for j in joins[1:]:
        w = amb.whoosh(int(0.5 * SR)) * 0.035; i0 = max(0, int((j - 0.25) * SR)); m = min(len(w), n - i0); mix[i0:i0 + m] += w[:m]
    g = amb.gong_hit(int(4.5 * SR)) * 0.045; i0 = len(voice); m = min(len(g), n - i0); mix[i0:i0 + m] += g[:m]
    vr = np.sqrt(np.mean(voice[np.abs(voice).max(1) > 0.01] ** 2)); cr = np.sqrt(np.mean(cta[np.abs(cta).max(1) > 0.01] ** 2))
    i0 = len(voice) + int(0.35 * SR); m = min(len(cta), n - i0); mix[i0:i0 + m] += cta[:m] * (vr / cr) * 0.95
    j0 = len(voice) + int((0.35 + hit - 0.04) * SR)
    th = amb.thunder(int(2.5 * SR)) * 0.08 + amb.gong_hit(int(2.5 * SR)) * 0.07; m = min(len(th), n - j0); mix[j0:j0 + m] += th[:m]
    dur = n / SR
    od = f'{ROOT}/final/shorts/{sid}'; tmp = f'{od}/_{name}_p'; os.makedirs(tmp, exist_ok=True)
    import soundfile as sf
    sf.write(f'{tmp}/a.wav', np.clip(mix, -1, 1), SR)
    top = top_layer(S['title']); endl = end_layer(sp['full']); endq = q_layer(S['q'])
    out_path = f'{od}/{name}_final.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', f'{tmp}/a.wav', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p',
                          '-c:a', 'aac', '-b:a', '192k', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.84:level=false',
                          '-shortest', out_path], stdin=subprocess.PIPE)
    # owner 6 Des: cover 0.1 s (3 frames) in the IG-grid style: scene + coloured panel + serif title + BAGIAN n/N + episode title
    from cover_ig import cover
    names = list(sp['shorts']); part = names.index(name) + 1
    ep = ' '.join(S['title']).title()
    cv = cover(film.frame(c, segs[0][0] + 0.5), sp.get('cover_title', sp['full']).upper(), part, len(names), ep, sp.get('cover_col', (112, 42, 54)))
    for _ in range(3): p.stdin.write(cv.tobytes())
    t_cover = 3
    last = None
    for k, (a, b) in enumerate(segs):
        nf = int(round((joins[k] + (b - a)) * FPS)) - int(round(joins[k] * FPS))
        for i in range(nf):
            if k == 0 and i < t_cover: continue
            fr = film.frame(c, a + i / FPS); out = compose(fr, top)
            if i < 3 and k > 0: out = cv2.addWeighted(out, 1 - 0.35 * (1 - i / 3), np.full_like(out, 255), 0.35 * (1 - i / 3), 0)
            p.stdin.write(out.tobytes()); last = fr
    nE = int(round(dur * FPS)) - int(round(t * FPS))
    base = cv2.GaussianBlur(cv2.resize(last, (W, int(W * 1080 / 1920))), (0, 0), 8)
    bgE = cv2.resize(base, (int(base.shape[1] * H / base.shape[0]), H)); x0 = (bgE.shape[1] - W) // 2
    bgE = (bgE[:, x0:x0 + W] * 0.35).astype(np.uint8)
    hf = int(round((0.35 + hit) * FPS))
    for i in range(nE):
        if i < hf:   # whisper: the question fades in on the dark blurred frame
            u = min(1.0, i / (0.5 * FPS)); out = bgE.copy(); over(out, endq, u); p.stdin.write(out.tobytes()); continue
        k = i - hf   # shout: white flash, card pops in
        s = 1.0 + 0.3 * max(0.0, 1 - k / 5)
        lay = cv2.warpAffine(endl, np.float32([[s, 0, W / 2 * (1 - s)], [0, s, H / 2 * (1 - s)]]), (W, H))
        out = bgE.copy(); over(out, lay, 1.0)
        if k < 3: out = cv2.addWeighted(out, 1 - 0.5 * (1 - k / 3), np.full_like(out, 255), 0.5 * (1 - k / 3), 0)
        p.stdin.write(out.tobytes())
    p.stdin.close(); p.wait()
    import shutil; shutil.rmtree(tmp)
    print(out_path, round(dur, 2), 's')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
