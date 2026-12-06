# cover_ig.py : first-frame cover (0.1 s) in the owner's IG-grid style (owner 6 Des 2026): scene on top, coloured panel below,
# serif title, thin rule, big part numeral + "BAGIAN n/N" + episode title. Text kept inside the 3:4 grid-crop safe zone.
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
W, H = 1080, 1920
FD = '/tmp/claude-0/-home-user-howcome-produksi/c0f8aac9-096b-52ee-a6ca-db9e37166708/scratchpad/tm/fonts'


def F(n, s, var=None):
    f = ImageFont.truetype(f'{FD}/{n}', s)
    if var:
        try: f.set_variation_by_name(var)
        except Exception: pass
    return f


def cover(frame_bgr, story, part, total, ep, col=(112, 42, 54)):
    sh = 1250; sw = int(1920 * sh / 1080)
    sc = cv2.resize(frame_bgr, (sw, sh), interpolation=cv2.INTER_AREA)[:, (sw - W) // 2:(sw - W) // 2 + W]
    img = np.zeros((H, W, 3), np.float32); img[:] = np.array(col[::-1], np.float32)
    a = np.ones((sh, 1, 1), np.float32); f0 = 900
    a[f0:, 0, 0] = np.linspace(1, 0, sh - f0) ** 1.3
    img[:sh] = sc * a + img[:sh] * (1 - a)
    im = Image.fromarray(cv2.cvtColor(img.astype(np.uint8), cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(im)
    ft = F('CormorantSC-SemiBold.ttf', 96); cream = (242, 232, 214)
    while d.textlength(story, font=ft) > W - 140 and ft.size > 60: ft = ft.font_variant(size=ft.size - 4)
    lines = [story]
    y = 1265 if len(lines) == 1 else 1205
    for ln in lines:
        d.text(((W - d.textlength(ln, font=ft)) / 2, y), ln, font=ft, fill=cream); y += 92
    y += 18; d.line([(W / 2 - 110, y), (W / 2 + 110, y)], fill=(220, 205, 185), width=3)
    fn = F('CormorantSC-SemiBold.ttf', 190); fe = F('CormorantSC-SemiBold.ttf', 74); fs = F('Oswald[wght].ttf', 26, b'Regular')
    num = str(part); nw = d.textlength(num, font=fn); ew = d.textlength(ep, font=fe)
    x0 = (W - (nw + 18 + ew)) / 2; yb = y + 40
    d.text((x0, yb - 20), num, font=fn, fill=cream)
    tag = f'BAGIAN {part} / {total}'; tx = x0 + nw + 18
    xx = tx
    for ch in tag: d.text((xx, yb + 40), ch, font=fs, fill=(225, 212, 192)); xx += d.textlength(ch, font=fs) + 3
    d.text((tx, yb + 78), ep, font=fe, fill=cream)
    return cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)


if __name__ == '__main__':
    import os; os.environ.setdefault('TM_BRIGHT', '1')
    from film import load
    from engine import Canvas
    film = load('x02_1'); c = Canvas(1920, 1080)
    out = cover(film.frame(c, 197.5), 'UNDANGAN WAYANG', 1, 12, 'Tamu Tanpa Bayangan')
    p = '/tmp/claude-0/-home-user-howcome-produksi/c0f8aac9-096b-52ee-a6ca-db9e37166708/scratchpad/tm_thumb/cover_ig.jpg'
    cv2.imwrite(p, out, [cv2.IMWRITE_JPEG_QUALITY, 92])
    g = out[240:1680]   # IG grid 3:4 crop preview
    cv2.imwrite(p.replace('.jpg', '_grid.jpg'), cv2.resize(g, (540, 720)))
    print(p)
