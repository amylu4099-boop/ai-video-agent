# -*- coding: utf-8 -*-
"""weihuanghou_v8c.py: v8 升级 - v6 配图 + Ken Burns + 严格字幕 (60号下三分之一居中)
"""
import os, subprocess, shutil

work = r'C:\Users\Michael\Desktop\AI视频生成agent\AI视频生成Agent\tmp\weihuanghou_smoke'
desk = r'C:\Users\Michael\Desktop\二创出片'

# 1. 已有 v7 资产
fr_dir = os.path.join(work, 'frames_v7b')
segs_dir = os.path.join(work, 'kenburns_v8_segs')
no_zoom = os.path.join(work, 'noaudio_v8_zoom.mp4')
no_sub = os.path.join(work, 'noaudio_v8_sub.mp4')
audio_mp3 = os.path.join(work, 'audio_v6b.mp3')
srt = os.path.join(work, 'subtitles_v8.srt')
final = os.path.join(desk, 'weihuanghou_v8_2026-08-12_01.mp4')

os.makedirs(segs_dir, exist_ok=True)
for f in os.listdir(segs_dir):
    os.remove(os.path.join(segs_dir, f))

# 2. Ken Burns 推近
fs = sorted([f for f in os.listdir(fr_dir) if f.startswith('frame_') and f.endswith('.jpg')])
N = len(fs)
audio_dur_cmd = subprocess.run(['ffprobe', '-v', 'quiet', '-show_entries', 'format=duration', '-of', 'csv=p=0', audio_mp3], capture_output=True, text=True)
a_dur = float(audio_dur_cmd.stdout.strip())
per = round(a_dur / N)
d_frames = per * 30
print(f'v8: {N} frames, per={per}s, d_frames={d_frames}')

for i, f in enumerate(fs):
    src = os.path.join(fr_dir, f)
    seg = os.path.join(segs_dir, 'seg_' + str(i).zfill(3) + '.mp4')
    vf = f'zoompan=z=1.0+0.0005*on:d={d_frames}:s=1080x1920:fps=30'
    subprocess.run(['ffmpeg', '-y', '-loop', '1', '-i', src, '-t', str(per), '-vf', vf, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-preset', 'fast', seg], capture_output=True)

# 3. concat
concat_list = os.path.join(segs_dir, 'concat.txt')
with open(concat_list, 'wb') as f:
    for i in range(N):
        seg = os.path.join(segs_dir, 'seg_' + str(i).zfill(3) + '.mp4').replace(chr(92), chr(47))
        f.write(('file ' + chr(39) + seg + chr(39) + chr(10)).encode('utf-8'))

subprocess.run(['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', concat_list, '-c:v', 'copy', no_zoom], capture_output=True)
print(f'v8 zoom mp4: {os.path.getsize(no_zoom) // 1024 // 1024 if os.path.exists(no_zoom) else "FAIL"} MB')

# 4. 加字幕 (60号 + 下三分之一居中)
# 下三分之一 = 1920 * 2/3 = 1280
# 用 y=1280 (底部居中区域上方)
srt_esc = srt.replace(chr(92), chr(47)).replace(':', '\\:')
sub_filter = (
    f"subtitles='{srt_esc}':"
    'force_style='
    "'FontName=Microsoft YaHei,FontSize=60,"
    "PrimaryColour=&H00FFFFFF&,"
    "Outline=3,OutlineColour=&H000000&,"
    "BorderStyle=1,"
    "MarginV=240,Alignment=2'"
)
subprocess.run(['ffmpeg', '-y', '-i', no_zoom, '-vf', sub_filter, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-preset', 'fast', no_sub], capture_output=True)
print(f'v8 sub mp4: {os.path.getsize(no_sub) // 1024 // 1024 if os.path.exists(no_sub) else "FAIL"} MB')

# 5. 合并音频
if os.path.exists(no_sub):
    subprocess.run(['ffmpeg', '-y', '-i', no_sub, '-i', audio_mp3, '-map', '0:v', '-map', '1:a', '-t', str(a_dur + 1), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', final], capture_output=True)
    if os.path.exists(final):
        sz = os.path.getsize(final) // 1024 // 1024
        dur = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', final], capture_output=True, text=True).stdout.strip()
        print(f'v8 FINAL: {final} | {dur}s | {sz}MB')