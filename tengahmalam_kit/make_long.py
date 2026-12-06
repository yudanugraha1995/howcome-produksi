# make_long.py <story> : one long 16:9 video (sid <story>_1) with burned subtitles + 1280x720 thumbnail (TM_BRIGHT=1)
import sys, os, subprocess, importlib
os.environ.setdefault('TM_BRIGHT', '1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from film import render, Timing, ROOT
import subs_k
story = sys.argv[1]; st = importlib.import_module(story); sid = f'{story}_1'
od = f'{ROOT}/final/{story}'; os.makedirs(od + '/subs', exist_ok=True)
src = render(sid, 'w'); dst = f'{od}/{sid}_16x9.mp4'; os.replace(src, dst)
T = Timing(sid); sb = f'{od}/subs/{sid}_16x9'
subs_k.write(subs_k.cues(T), [(0.1, T.dur, st.TITLE)], sb, 'w')
out = f'{od}/{story}_LONG_SUB.mp4'
subs_k.burn(dst, sb + '.ass', out, crf='21', preset='medium')
os.remove(dst)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', '0.03', '-i', out, '-frames:v', '1', '-vf', 'scale=1280:720', '-q:v', '2', f'{od}/{story}_cover.jpg'], check=True)
print(out)
