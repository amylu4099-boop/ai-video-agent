# -*- coding: utf-8 -*-
"""wunv_v5c.py: 五位传奇女性 v5 - MiniMax image-01 生图 + ffmpeg 合成
- 23 张 1024x1820 AI 古风图 (hook 4 + segs 16 + end 3)
- 主题: 5 位传奇女性 (西施/武则天/李清照/花木兰/孝庄太后)
- 风格: photorealistic traditional Chinese painting, 9:16
- ffmpeg 帧合成 + 音视频合并
"""
import os, sys, json, urllib.request, ssl, base64, subprocess, time
sys.stdout.reconfigure(encoding='utf-8')
KEY = os.environ['MINIMAX_API_KEY']
WORK = r'C:\Users\Michael\Desktop\AI视频生成agent\AI视频生成Agent\tmp\wunv_smoke'
DESK = r'C:\Users\Michael\Desktop\二创出片'
ctx = ssl.create_default_context()
W, H = 1024, 1820

script = json.load(open(os.path.join(WORK, 'script_v5b.json'), encoding='utf-8'))
parts = list(script['hook']) + [s['text'] for s in script['segments']] + list(script['ending'])
N = len(parts)
print('parts:', N, flush=True)

ai_dir = os.path.join(WORK, 'ai_imgs_v5b')
os.makedirs(ai_dir, exist_ok=True)

BASE = 'ancient Chinese traditional painting, photorealistic, historical women figures, dramatic cinematic lighting, vertical portrait 9:16 composition, traditional Chinese hanfu costumes, elegant and powerful, golden hour warm lighting'

# 5 位女性的差异化场景
SCENES = {
    'xishi':   'ancient Chinese beauty Xi Shi in traditional hanfu standing by river, misty water reflection, spring colors, legendary beauty in Yue kingdom, 9:16 portrait',
    'wuzetian':'Chinese Empress Wu Zetian in imperial golden phoenix crown and red dragon robes, Tang dynasty palace throne room, dramatic imperial lighting, powerful female emperor, 9:16 portrait',
    'liqingzhao':'ancient Chinese female poet Li Qingzhao in elegant hanfu writing calligraphy, traditional study room with paper scrolls and ink, melancholic autumn atmosphere, Song dynasty scholar woman, 9:16 portrait',
    'mulan':   'Chinese female warrior Hua Mulan in armor riding war horse through battlefield, dramatic war scene, dust and battle flags, northern dynasty military scene, 9:16 portrait',
    'xiaozhuang': 'Chinese Empress Dowager Xiaozhuang in traditional Qing dynasty court robes, warm palace interior, wise elderly empress, 9:16 portrait',
    'hook':    'ancient Chinese five legendary women silhouettes in traditional painting style, dramatic warm sunset, symbolic composition, 9:16 portrait',
    'mid':     'ancient Chinese legendary woman in traditional hanfu, elegant and powerful, palace or study background, 9:16 portrait',
    'end':     'elderly Chinese woman historian contemplating, standing by ancient scroll, soft warm light, reflection scene, 9:16 portrait',
}

def pick_scene(idx, total):
    if idx < 4: return SCENES['hook']
    if idx >= total - 3: return SCENES['end']
    # 5 位女性轮换
    if idx in [4, 5]: return SCENES['xishi']
    if idx in [6, 7]: return SCENES['wuzetian']
    if idx in [8, 9, 10]: return SCENES['liqingzhao']
    if idx in [11, 12, 13]: return SCENES['mulan']
    if idx in [14, 15, 16]: return SCENES['xiaozhuang']
    return SCENES['mid']

q = chr(34)
img_ok = 0
t_start = time.time()
for i, txt in enumerate(parts):
    out = os.path.join(ai_dir, 'ai_' + str(i+1).zfill(3) + '.png')
    if os.path.exists(out) and os.path.getsize(out) > 10000:
        img_ok += 1
        continue
    scene = pick_scene(i, N)
    prompt = scene + ', ' + BASE
    body = json.dumps({'model': 'image-01', 'prompt': prompt, 'width': W, 'height': H, 'n': 1, 'response_format': 'base64'}).encode('utf-8')
    req = urllib.request.Request('https://api.minimaxi.com/v1/image_generation', data=body, headers={'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json'})
    t0 = time.time()
    try:
        r = urllib.request.urlopen(req, context=ctx, timeout=300)
        d = json.loads(r.read())
        b64 = d.get('data', {}).get('image_base64', [])
        if b64:
            img = base64.b64decode(b64[0])
            with open(out, 'wb') as f:
                f.write(img)
            img_ok += 1
            if (i+1) % 5 == 0:
                print(f'  img {i+1}/{N} OK {round(time.time()-t_start,1)}s', flush=True)
    except Exception as e:
        print(f'  img {i+1} FAIL {str(e)[:80]}', flush=True)
print('images done:', img_ok, '/', N, round((time.time()-t_start)/60, 1), 'min', flush=True)

# 合成 frames (resize 到 1080x1920)
from PIL import Image
frames_dir = os.path.join(WORK, 'frames_v5b')
os.makedirs(frames_dir, exist_ok=True)
for i in range(1, N+1):
    src = os.path.join(ai_dir, 'ai_' + str(i).zfill(3) + '.png')
    dst = os.path.join(frames_dir, 'frame_' + str(i).zfill(3) + '.jpg')
    if os.path.exists(src) and not os.path.exists(dst):
        img = Image.open(src).convert('RGB')
        if img.size != (1080, 1920):
            img = img.resize((1080, 1920), Image.LANCZOS)
        img.save(dst, quality=88)

# 合成视频
audio = os.path.join(WORK, 'audio_v5b.mp3')
r = subprocess.run(['ffprobe', '-v', 'quiet', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', audio], capture_output=True, text=True)
a_dur = float(r.stdout.strip())
per = a_dur / N
print('audio:', round(a_dur, 1), 's, per:', round(per, 2), 's', flush=True)
concat = os.path.join(WORK, 'concat_v5b.txt')
with open(concat, 'w', encoding='utf-8') as f:
    for i in range(1, N+1):
        fp = os.path.join(frames_dir, 'frame_' + str(i).zfill(3) + '.jpg')
        f.write('file ' + q + fp + q + '\n')
        f.write('duration ' + format(per, '.3f') + '\n')
    f.write('file ' + q + os.path.join(frames_dir, 'frame_' + str(N).zfill(3) + '.jpg') + q + '\n')
no_audio = os.path.join(WORK, 'noaudio_v5b.mp4')
subprocess.run(['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', concat, '-vsync', 'vfr', '-vf', 'scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black,setsar=1,fps=30', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-preset', 'fast', no_audio], capture_output=True, text=True, encoding='utf-8', errors='ignore')
final = os.path.join(DESK, 'wunv_v5_' + time.strftime('%Y-%m-%d') + '_01.mp4')
subprocess.run(['ffmpeg', '-y', '-i', no_audio, '-i', audio, '-map', '0:v', '-map', '1:a', '-t', str(a_dur + 1), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', final], capture_output=True, text=True, encoding='utf-8', errors='ignore')
r = subprocess.run(['ffprobe', '-v', 'quiet', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', final], capture_output=True, text=True)
v_dur = float(r.stdout.strip() or 0)
print('=' * 60, flush=True)
print('FINAL:', final, flush=True)
print('duration:', round(v_dur, 1), 's,', os.path.getsize(final)//1024//1024, 'MB', flush=True)
print('target 7-8min=420-480s, accept 6.5-8.5min(390-510s)', flush=True)