# -*- coding: utf-8 -*-
"""v7c_template.py: v7 通用模板 - v6 风格 + Ken Burns + 字幕
用法: 修改 WORK, MP4_FINAL
前置: 跑完 v6b 后 (产生 script_v6b.json, audio_v6b.mp3, frames_v7b/)
"""
import os, subprocess, shutil, whisper

WORK = r'<WORK_DIR>'
SCRIPT_JSON = os.path.join(WORK, 'script_v6b.json')
AUDIO_MP3 = os.path.join(WORK, 'audio_v6b.mp3')
FRAMES_DIR = os.path.join(WORK, 'frames_v7b')
SEGS_DIR = os.path.join(WORK, 'kenburns_segs')
MP4_FINAL = r'<OUTPUT_MP4>'

# 1. wav
audio_wav = os.path.join(WORK, 'audio_v6b.wav')
subprocess.run(['ffmpeg', '-y', '-i', AUDIO_MP3, '-ar', '24000', '-ac', '1', '-c:a', 'pcm_s16le', audio_wav], capture_output=True)
r = subprocess.run(['ffprobe','-v','quiet','-show_entries','format=duration','-of','csv=p=0',AUDIO_MP3], capture_output=True, text=True)
a_dur = float(r.stdout.strip())
print('audio:', round(a_dur,1), 's')

# 2. SRT (whisper word_timestamps)
model = whisper.load_model('base', device='cpu')
r = model.transcribe(audio_wav, language='zh', word_timestamps=True, verbose=False)
def to_srt(t):
    h=int(t//3600); m=int((t%3600)//60); s=t%60
    return f'{h:02d}:{m:02d}:{s:06.3f}'.replace('.', ',')
srt = ''
nid = 1
for seg in r['segments']:
    ws = seg.get('words', [])
    if not ws: continue
    cur=[]; cs=None
    for w in ws:
        t=w.get('word','').strip()
        if not t: continue
        if cs is None: cs=w['start']
        cur.append(t)
        if (w['end']-cs)>5 or len(cur)>15:
            srt += f'{nid}\n{to_srt(cs)} --> {to_srt(w["end"])}\n' + ''.join(cur) + '\n\n'
            nid+=1; cur=[]; cs=None
    if cur:
        srt += f'{nid}\n{to_srt(cs)} --> {to_srt(ws[-1]["end"])}\n' + ''.join(cur) + '\n\n'
        nid+=1
srt_path = os.path.join(WORK, 'subtitles.srt')
open(srt_path, 'w', encoding='utf-8').write(srt)
print('SRT:', nid-1, 'blocks')

# 3. Ken Burns
fs = sorted([f for f in os.listdir(FRAMES_DIR) if f.startswith('frame_') and f.endswith('.jpg')])
N = len(fs)
per = round(a_dur / N)
d = per * 30
if os.path.exists(SEGS_DIR): shutil.rmtree(SEGS_DIR)
os.makedirs(SEGS_DIR)
for i, f in enumerate(fs):
    src = os.path.join(FRAMES_DIR, f)
    seg = os.path.join(SEGS_DIR, f'seg_{i:03d}.mp4')
    vf = f'zoompan=z=1.0+0.0005*on:d={d}:s=1080x1920:fps=30'
    subprocess.run(['ffmpeg','-y','-loop','1','-i',src,'-t',str(per),'-vf',vf,'-c:v','libx264','-pix_fmt','yuv420p','-preset','fast',seg], capture_output=True)

# 4. concat zoom
concat_list = os.path.join(SEGS_DIR, 'concat.txt')
with open(concat_list, 'wb') as f:
    for i in range(N):
        seg = os.path.join(SEGS_DIR, f'seg_{i:03d}.mp4').replace(chr(92), chr(47))
        f.write(('file ' + chr(39) + seg + chr(39) + chr(10)).encode('utf-8'))
no_zoom = os.path.join(WORK, 'noaudio_zoom.mp4')
subprocess.run(['ffmpeg','-y','-f','concat','-safe','0','-i',concat_list,'-c:v','copy',no_zoom], capture_output=True)

# 5. 字幕
no_sub = os.path.join(WORK, 'noaudio_with_sub.mp4')
srt_esc = srt_path.replace(chr(92), chr(47)).replace(':', '\\:')
subprocess.run(['ffmpeg','-y','-i',no_zoom,'-vf',f"subtitles='{srt_esc}':force_style='FontName=Microsoft YaHei,FontSize=16,PrimaryColour=&H00FFFFFF&,Outline=2,OutlineColour=&H000000&,MarginV=80,Alignment=2'",'-c:v','libx264','-pix_fmt','yuv420p','-preset','fast',no_sub], capture_output=True)

# 6. 合并
subprocess.run(['ffmpeg','-y','-i',no_sub,'-i',AUDIO_MP3,'-map','0:v','-map','1:a','-t',str(a_dur+1),'-c:v','copy','-c:a','aac','-b:a','192k',MP4_FINAL], capture_output=True)
print('FINAL:', MP4_FINAL, os.path.getsize(MP4_FINAL)//1024//1024 if os.path.exists(MP4_FINAL) else 'FAIL', 'MB')