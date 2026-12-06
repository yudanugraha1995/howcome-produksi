# make_hl.py <sid> <name> : 9:16 highlight Short (~35-40 s) cut from a long 16:9 film, owner 6 Des 2026.
# Jump-cut segments of the existing narration (hook first), 16:9 picture in the middle over a blurred copy,
# title on top, subtitles under the picture, whoosh on every cut, last 5 s = big "CERITA LENGKAPNYA DI YOUTUBE" card.
import sys, os, json, subprocess
os.environ.setdefault('TM_BRIGHT', '1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from film import load, Timing, ROOT, FPS
import subs_k

FD = f'{ROOT}/fonts'
W, H = 1080, 1920
PY, PH = 640, 720            # picture top / height in the 9:16 frame
END = 5.0
SPEC = {
    'x02_1': dict(full='Undangan Wayang dari Desa yang Hilang', cover_title='Undangan Wayang', cover_col=(112, 42, 54), shorts={
        'hl01': dict(title=['TAMU', 'TANPA BAYANGAN'], segs=[(23, None), (17, None), (19, None), (25, None), (27, None)],
                     # v2 (owner 6 Des: versi padat + suara CTA ElevenLabs Dhawa): (line, first word idx, last word idx)
                     segs2=[(23,), (17, 6, 16), (19,), (25,), (27,)], cta='x02_hl01.mp3', q='LAKON APA YANG AKHIRNYA DIA MAINKAN...?',
                     boom=('x02_hl01_boom.mp3', 4.03)),
        'hl02': dict(title=['WAYANG', 'BERWAJAH TAMU'], segs=[(31, 'Wajah'), (0, None), (29, None), (30, None), (39, None)],
                     segs2=[(31, 4), (0,), (29,), (30, 0, 6), (39, 3, 22)], cta='x02_hl02.mp3', q='UTANG GURUNYA HARUS DIBAYAR...',
                     boom=('x02_hl02_boom.mp3', 4.93)),
        # owner 6 Des: 1 video panjang -> 12 Short (hl01..hl12). Twist bayangan Ki Darmo disimpan untuk video panjang.
        'hl03': dict(title=['UNDANGAN', 'TENGAH MALAM'], segs2=[(12,), (7, 0, 12), (9,), (10,), (11,)], q='BERANIKAH KAMU MENERIMA UNDANGAN ITU...?', boom=('x02_hl03_boom.mp3', 3.17)),
        'hl04': dict(title=['DESA', 'YANG TERLALU TERANG'], segs2=[(16,), (14, 0, 6), (15,), (17, 6, 16), (18, 0, 7)], q='DESA APA SEBENARNYA ITU...?', boom=('x02_hl04_boom.mp3', 2.93)),
        'hl05': dict(title=['TAK ADA', 'JEJAK KAKI'], segs2=[(20, 10, 26), (20, 0, 7), (21,), (22,), (23,)], q='SIAPA SEBENARNYA PARA TAMU ITU...?', boom=('x02_hl05_boom.mp3', 3.25)),
        'hl06': dict(title=['LAKON DESA', 'YANG DIKUBUR'], segs2=[(27,), (28,), (32,), (33,)], q='APA YANG TERJADI LIMA PULUH TAHUN LALU...?', boom=('x02_hl06_boom.mp3', 3.65)),
        'hl07': dict(title=['DALANG', 'YANG KABUR'], segs2=[(36,), (34,), (35,), (37,)], q='SIAPA DALANG YANG KABUR ITU...?', boom=('x02_hl07_boom.mp3', 2.85)),
        'hl08': dict(title=['PERTUNJUKAN', 'BELUM SELESAI'], segs2=[(41, 3, 15), (40,), (42,), (43,), (44,)], q='BISAKAH MEREKA BERTAHAN SAMPAI PAGI...?', boom=('x02_hl08_boom.mp3', 3.25)),
        'hl09': dict(title=['JANGAN', 'BERHENTI MENABUH'], segs2=[(44,), (45,), (46,), (47,), (48,)], q='APAKAH PAK KARTO SELAMAT...?', boom=('x02_hl09_boom.mp3', 2.93)),
        'hl10': dict(title=['EMAS', 'JADI KARAT'], segs2=[(58,), (52,), (55,), (56,)], q='TAPI CERITA INI BELUM SELESAI...', boom=('x02_hl10_boom.mp3', 3.56)),
        'hl11': dict(title=['BAYARANNYA', 'BUKAN EMAS'], segs2=[(4, 0, 9), (57,), (59,), (60,), (61,)], q='APA YANG SEKAR LIHAT DI LAYAR...?', boom=('x02_hl11_boom.mp3', 3.08)),
        'hl12': dict(title=['JURAGAN', 'BUTUH SINDEN'], segs2=[(70,), (6,), (7, 0, 12), (68,)], q='SIAPA YANG AKAN JADI SINDENNYA...?', boom=('x02_hl12_boom.mp3', 3.65)),
    }),
}


def font(n, s, var=None):
    f = ImageFont.truetype(f'{FD}/{n}', s)
    if var:
        try: f.set_variation_by_name(var)
        except Exception: pass
    return f


def ctext(d, y, txt, f, fill, stroke, sfill=(0, 0, 0), track=0):
    w = sum(d.textlength(ch, font=f) + track for ch in txt) - track if track else d.textlength(txt, font=f)
    x = (W - w) / 2
    if track:
        for ch in txt:
            d.text((x, y), ch, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill); x += d.textlength(ch, font=f) + track
    else:
        d.text((x, y), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill)


def top_layer(title):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ctext(d, 200, 'CERITA TENGAH MALAM', font('Oswald[wght].ttf', 40, b'Bold'), (235, 240, 236), 3, track=6)
    f = font('Bangers-Regular.ttf', 150); y = 262
    for k, ln in enumerate(title):
        ctext(d, y, ln, f, (255, 214, 10) if k == 0 else (255, 255, 255), 9); y += 150
    return np.array(im)


def sub_layer(txt):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = font('Montserrat-Black.ttf', 60); words = txt.upper().split(); lines = ['']
    for w in words:
        t = (lines[-1] + ' ' + w).strip()
        if d.textlength(t, font=f) > W - 120 and lines[-1]: lines.append(w)
        else: lines[-1] = t
    y = PY + PH + 90
    for ln in lines[:3]:
        ctext(d, y, ln, f, (255, 255, 255), 8, (10, 10, 10)); y += 76
    return np.array(im)


def end_layer(full):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ctext(d, 560, 'CERITA LENGKAPNYA', font('Bangers-Regular.ttf', 130), (255, 255, 255), 9)
    ctext(d, 700, 'DI YOUTUBE', font('Bangers-Regular.ttf', 190), (255, 214, 10), 11)
    cx, cy = W / 2, 1010; bw, bh = 230, 160   # red play button
    d.rounded_rectangle([cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2], 44, fill=(230, 33, 23), outline=(0, 0, 0), width=6)
    d.polygon([(cx - 34, cy - 44), (cx - 34, cy + 44), (cx + 48, cy)], fill=(255, 255, 255))
    f = font('Montserrat-Black.ttf', 58); words = full.upper().split(); lines = ['']
    for w in words:
        t = (lines[-1] + ' ' + w).strip()
        if d.textlength(t, font=f) > W - 140 and lines[-1]: lines.append(w)
        else: lines[-1] = t
    y = 1150
    for ln in lines:
        ctext(d, y, ln, f, (255, 255, 255), 7); y += 72
    ctext(d, y + 40, 'CHANNEL: TENGAH MALAM', font('Oswald[wght].ttf', 54, b'Bold'), (255, 214, 10), 5, track=4)
    return np.array(im)


def over(base, lay, a=1.0):
    al = lay[..., 3:4].astype(np.float32) / 255 * a
    base[:] = (base * (1 - al) + lay[..., 2::-1] * al).astype(np.uint8)  # layer RGBA -> BGR


def compose(fr, top):
    bg = cv2.resize(fr, (int(1920 * H / 1080), H))[:, (int(1920 * H / 1080) - W) // 2:][:, :W]
    bg = (cv2.GaussianBlur(cv2.resize(bg, (W // 8, H // 8)), (0, 0), 3)); bg = cv2.resize(bg, (W, H))
    bg = (bg * 0.42).astype(np.uint8)
    fg = cv2.resize(fr[:, 150:1770], (W, PH), interpolation=cv2.INTER_AREA)
    bg[PY:PY + PH] = fg
    cv2.rectangle(bg, (0, PY - 3), (W - 1, PY + PH + 2), (20, 20, 20), 3)
    over(bg, top)
    return bg


def main(sid, name):
    sp = SPEC[sid]; S = sp['shorts'][name]; T = Timing(sid); film = load(sid)
    from engine import Canvas
    c = Canvas(1920, 1080)
    segs = []
    for li, wd in S['segs']:
        a = max(0.0, (T.find(li, wd) if wd else T.L(li)) - 0.12); b = T.Le(li) + 0.28
        segs.append((a, b))
    ev = subs_k.cues(T)
    od = f'{ROOT}/final/shorts/{sid}'; os.makedirs(od, exist_ok=True)
    tmp = f'{od}/_{name}'; os.makedirs(tmp, exist_ok=True)
    # ---- audio
    SR = 48000
    raw = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{ROOT}/audio/{sid}_final.m4a', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                                       capture_output=True).stdout, np.float32).reshape(-1, 2)
    bed = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{ROOT}/audio/{sid}_bed.wav', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                                       capture_output=True).stdout, np.float32).reshape(-1, 2)
    import amb
    parts, joins, t = [], [], 0.0
    for k, (a, b) in enumerate(segs):
        x = raw[int(a * SR):int(b * SR)].copy(); n = len(x); f = int(0.04 * SR)
        x[:f] *= np.linspace(0, 1, f)[:, None]; x[-f:] *= np.linspace(1, 0, f)[:, None]
        parts.append(x); joins.append(t); t += n / SR
    voice = np.concatenate(parts); NE = int(END * SR)
    tail = bed[int(segs[-1][1] * SR):int(segs[-1][1] * SR) + NE].copy()
    tail = np.pad(tail, ((0, NE - len(tail)), (0, 0))) * np.linspace(1, 0, NE)[:, None] ** 1.5
    mix = np.concatenate([voice, tail])
    wl = int(0.5 * SR)
    for j in joins[1:]:
        w = amb.whoosh(wl) * 0.035; i0 = max(0, int((j - 0.25) * SR)); m = min(wl, len(mix) - i0)
        mix[i0:i0 + m] += w[:m]
    g = amb.gong_hit(int(4.5 * SR)) * 0.06; i0 = len(voice); m = min(len(g), len(mix) - i0); mix[i0:i0 + m] += g[:m]
    dur = len(mix) / SR
    import soundfile as sf
    sf.write(f'{tmp}/a.wav', np.clip(mix, -1, 1), SR)
    # ---- video
    top = top_layer(S['title']); endl = end_layer(sp['full']); subcache = {}
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', f'{tmp}/a.wav', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p',
                          '-c:a', 'aac', '-b:a', '192k', '-af', 'loudnorm=I=-14:TP=-1.0:LRA=11', '-shortest', f'{od}/{name}.mp4'], stdin=subprocess.PIPE)
    last = None
    for k, (a, b) in enumerate(segs):
        nf = int(round((b - a) * FPS)) if k < len(segs) - 1 else int(round((joins[-1] + (b - a)) * FPS)) - int(round(joins[-1] * FPS))
        nf = int(round((joins[k] + (b - a)) * FPS)) - int(round(joins[k] * FPS))
        for i in range(nf):
            tt = a + i / FPS; fr = film.frame(c, tt); out = compose(fr, top)
            if i < 3 and k > 0: out = cv2.addWeighted(out, 1 - 0.35 * (1 - i / 3), np.full_like(out, 255), 0.35 * (1 - i / 3), 0)
            cur = [e for e in ev if e[0] <= tt < e[1]]
            if cur:
                s = cur[0][2]
                if s not in subcache: subcache[s] = sub_layer(s)
                over(out, subcache[s])
            p.stdin.write(out.tobytes()); last = fr
    nE = int(round(dur * FPS)) - int(round(t * FPS))
    base = cv2.GaussianBlur(cv2.resize(last, (W, int(W * 1080 / 1920))), (0, 0), 8)
    bgE = cv2.resize(base, (int(base.shape[1] * H / base.shape[0]), H)); x0 = (bgE.shape[1] - W) // 2
    bgE = (bgE[:, x0:x0 + W] * 0.35).astype(np.uint8)
    for i in range(nE):
        u = min(1.0, i / (0.35 * FPS)); s = 0.7 + 0.3 * (1 - (1 - u) ** 3)
        lay = endl if s >= 0.999 else cv2.warpAffine(endl, np.float32([[s, 0, W / 2 * (1 - s)], [0, s, H / 2 * (1 - s)]]), (W, H))
        out = bgE.copy(); over(out, lay, u); p.stdin.write(out.tobytes())
    p.stdin.close(); p.wait()
    import shutil; shutil.rmtree(tmp)
    print(f'{od}/{name}.mp4', round(dur, 2), 's')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
