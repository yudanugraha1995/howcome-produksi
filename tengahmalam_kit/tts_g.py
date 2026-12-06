# tts_g.py <sid> : Gemini TTS (Google AI Studio, voice Leda) in chunks of lines -> audio/<sid>_chunks/NN.wav + chunks.json
import json, subprocess, base64, sys, time, os
sid = sys.argv[1]
MODEL = os.environ.get('GTTS_MODEL', 'gemini-3.8-flash-tts')
raw = [l.strip() for l in open(f'naskah/{sid}.txt') if l.strip()]
lines = [l.split('|', 1)[-1].strip() for l in raw]
# chunk boundaries: ~9 lines, prefer to break where a line starts a new beat
MAXW = int(os.environ.get('GTTS_MAXW', '150'))
chunks, cur, w = [], [], 0
for i, l in enumerate(lines):
    n = len(l.split())
    if cur and w + n > MAXW:
        chunks.append(cur); cur, w = [], 0
    cur.append(i); w += n
if cur: chunks.append(cur)
od = f'audio/{sid}_chunks' + os.environ.get('GTTS_TAG', ''); os.makedirs(od, exist_ok=True)
meta = []
for k, idx in enumerate(chunks):
    out = f'{od}/{k:02d}.wav'
    text = '\n'.join(lines[i] for i in idx)
    if os.path.exists(out) and os.path.exists(out + '.txt') and open(out + '.txt').read() == text:
        meta.append(dict(k=k, lines=idx, wav=out)); continue
    body = {"contents": [{"parts": [{"text": text}]}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": "Leda"}}}}}
    for attempt in range(5):
        r = subprocess.run(['curl', '-s', '-X', 'POST', f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent',
                            '-H', 'Content-Type: application/json', '-d', json.dumps(body)], capture_output=True, text=True).stdout
        try: d = json.loads(r)
        except Exception: d = {'error': {'message': r[:200]}}
        if 'candidates' in d and d['candidates'][0].get('content', {}).get('parts'): break
        msg = str(d.get('error', d))[:200]; print('chunk', k, 'attempt', attempt, msg, flush=True)
        time.sleep(65 if '429' in msg or 'quota' in msg.lower() or 'RESOURCE' in msg else 8)
    else:
        print('TTS FAIL chunk', k); sys.exit(1)
    p = d['candidates'][0]['content']['parts'][0]['inlineData']
    b = base64.b64decode(p['data'])
    if 'wav' in p['mimeType']: open(out, 'wb').write(b)
    else:
        open(out + '.pcm', 'wb').write(b)
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 's16le', '-ar', '24000', '-ac', '1', '-i', out + '.pcm', out], check=True); os.remove(out + '.pcm')
    open(out + '.txt', 'w').write(text)
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out], capture_output=True, text=True).stdout)
    print(f'chunk {k}: lines {idx[0]}-{idx[-1]} {len(text.split())} words -> {dur:.1f}s', flush=True)
    meta.append(dict(k=k, lines=idx, wav=out))
json.dump(dict(model=MODEL, chunks=meta), open(f'{od}/chunks.json', 'w'))
print('done', len(meta), 'chunks')
