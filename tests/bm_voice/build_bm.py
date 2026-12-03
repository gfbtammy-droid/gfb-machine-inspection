import sys, os, re, glob, subprocess, json, numpy as np, soundfile as sf
key, wav, starts, out = sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3].split(',')], sys.argv[4]
a, sr = sf.read(wav); T = len(a) / sr
o = subprocess.run(['ffmpeg','-hide_banner','-i',wav,'-af','silencedetect=noise=-45dB:d=0.12','-f','null','-'],capture_output=True,text=True).stderr
ss = [float(x) for x in re.findall(r'silence_start: ([0-9.]+)', o)]; se = [float(x) for x in re.findall(r'silence_end: ([0-9.]+)', o)]
sil = []   # pauses: runs of 20 ms slices quieter than -40 dB lasting at least 0.1 s
hop = sr // 50; rms = [20*np.log10(np.sqrt((a[k:k+hop]**2).mean()) + 1e-9) for k in range(0, len(a) - hop, hop)]
k = 0
while k < len(rms):
    if rms[k] < -40:
        j = k
        while j < len(rms) and rms[j] < -40: j += 1
        if (j - k) * 0.02 >= 0.1: sil.append((k * 0.02, j * 0.02))
        k = j
    else: k += 1
def snap(t):   # move a whole-second paragraph time to the end of the nearest pause (speech onset)
    if t <= 0.01: return 0.0
    c = [(s, e) for s, e in sil if t - 0.15 <= e <= t + 1.15]   # Descript gives the start second, rounded down
    if not c: print('FALLBACK at', t); return t
    big = [x for x in c if x[1] - x[0] >= 0.2]   # the gap between lines comes first; a comma pause comes later
    return (big[0] if big else max(c, key=lambda x: x[1] - x[0]))[1] - 0.04
st = [snap(t) for t in starts] + [T]
frames = sorted(glob.glob('/tmp/micvid/bm/%s/[0-9][0-9].jpg' % key)); assert len(frames) == len(starts), (len(frames), len(starts))
env = np.abs(a)
def trim(x):
    idx = np.where(np.abs(x) > 0.01)[0]
    return x[max(0, idx[0] - int(0.03*sr)): idx[-1] + int(0.08*sr)] if len(idx) else x
d = os.path.dirname(os.path.abspath(out)); w = os.path.join(d, 'w_' + key); os.makedirs(w, exist_ok=True)
track = []; parts = []; info = []
for i, p in enumerate(frames):
    seg = trim(a[int(st[i]*sr): int(st[i+1]*sr)]); lead = 0.6 if i == 0 else 0.35
    dur = round(max(2.4, lead + len(seg)/sr + 0.9) * 30) / 30
    n = int(round(dur * 30)) * sr // 30; buf = np.zeros(n, np.float32); s0 = int(lead*sr); m = min(len(seg), n - s0); buf[s0:s0+m] = seg[:m]; track.append(buf)
    vf = 'scale=720:1280,format=yuv420p,loop=-1:1,trim=duration=%.4f' % dur
    if i == 0: vf += ',fade=t=in:st=0:d=0.4'
    if i == len(frames) - 1: vf += ',fade=t=out:st=%.2f:d=0.5' % (dur - 0.5)
    q = os.path.join(w, 's%02d.mp4' % i)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate','30','-i',p,'-vf',vf,'-r','30','-c:v','libx264','-crf','24','-preset','veryfast','-tune','stillimage','-pix_fmt','yuv420p',q],check=True); parts.append(q)
    info.append('%2d start %6.2f speech %5.2fs screen %5.2fs' % (i, st[i], len(seg)/sr, dur))
open(w+'/l.txt','w').write(''.join("file '%s'\n" % x for x in parts))
sf.write(w+'/voice.wav', np.concatenate(track), sr)
tmp = out + '.part.mp4'
subprocess.run(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i',w+'/l.txt','-i',w+'/voice.wav','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','96k','-ar','48000','-af','loudnorm=I=-16:TP=-1.5:LRA=11','-shortest','-movflags','+faststart',tmp],check=True)
os.replace(tmp, out); print('\n'.join(info)); print(out, round(sum(len(t) for t in track)/sr,1), 's')
