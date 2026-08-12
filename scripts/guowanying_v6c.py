# -*- coding: utf-8 -*-
"""guowanying_v6c.py: 郭婉莹 v6 配图 - 低饱和胶片质感 + 民国上海色调
- v6 流程: 提取参考图特征 -> 写风格 prompt -> 生成
- 主题: 郭婉莹一生 (1909-1998, 上海永安百货千金)
- 14 张 1024x1820 AI 古风图
- 风格: low saturation film photography, 1930s-1980s Shanghai vintage
"""
import os, sys, json, urllib.request, ssl, base64, subprocess, time
sys.stdout.reconfigure(encoding='utf-8')
KEY = os.environ['MINIMAX_API_KEY']
WORK = r'C:\Users\Michael\Desktop\AI视频生成agent\AI视频生成Agent\tmp\guowanying_smoke'
DESK = r'C:\Users\Michael\Desktop\二创出片'
ctx = ssl.create_default_context()
W, H = 1024, 1820

script = json.load(open(os.path.join(WORK, 'script_v6b.json'), encoding='utf-8'))
parts = list(script['hook']) + [s['text'] for s in script['segments']] + list(script['ending'])
N = len(parts)
print('parts:', N, flush=True)

ai_dir = os.path.join(WORK, 'ai_imgs_v6b')
os.makedirs(ai_dir, exist_ok=True)

# v6 风格: 低饱和胶片质感 + 民国上海色调
# 参考图特征 (本流程"模拟"提取): 1930s-1980s 老照片, 偏黄/偏青色调, 胶片颗粒, 柔光, 叙事感
V6_BASE = 'low saturation film photography, 1930s-1980s Chinese vintage aesthetic, desaturated warm tones, subtle film grain, soft natural light, nostalgic atmosphere, cinematic composition, 9:16 vertical portrait, photorealistic, documentary style'

# 7 个角度的差异化场景 (按段位自动选)
SCENES = {
    'hook':      '1930s Shanghai art deco Yong an Department Store facade, Nanjing Road bustling street, period costumes and rickshaws, vintage film grain, nostalgic golden hour, 9:16 portrait',
    'birth':     '1909 Sydney Australia gentle Chinese baby girl with aristocratic family, Edwardian style home interior, soft natural window light, vintage sepia tone, 9:16 portrait',
    'youth':     '1920s young Chinese aristocratic girl in elegant qipao dress playing piano in luxurious Shanghai apartment, art deco interior, soft afternoon window light, vintage film aesthetic, 9:16 portrait',
    'marriage':  '1930s Shanghai elegant Chinese woman in wedding qipao refusing golden gifts, dramatic side light, vintage romantic atmosphere, soft bokeh, 9:16 portrait',
    'revolution':'1950s Shanghai elegant Chinese woman in plain clothes donating property to state, documentary style, soft light, dignified expression, vintage tone, 9:16 portrait',
    'cultural_revolution':'1966 elderly Chinese woman in simple blue work clothes sweeping streets, harsh documentary lighting, low saturation gritty realism, vintage 1960s, 9:16 portrait',
    'farm':      '1968 elderly Chinese woman in simple rural clothes working on pig farm, straw hut, harsh natural light, weathered hands, documentary vintage, 9:16 portrait',
    'toilet':    '1970s elderly dignified Chinese woman kneeling washing public toilet in Shanghai alley, simple rubber boots, blue work clothes, soft side light through door, low saturation, 9:16 portrait',
    'teach':     '1980s elderly Chinese woman professor teaching English at university, simple blue cotton jacket, white chalk in hand, vintage classroom, soft natural light, 9:16 portrait',
    'old_age':   '1980s very elderly Chinese woman sitting peacefully in small Shanghai apartment, soft golden hour window light, dignified wise smile, vintage film grain, 9:16 portrait',
    'ending':    '1998 peaceful elderly Chinese woman in Shanghai simple home, hand of daughter holding hers, soft warm light, farewell atmosphere, vintage sepia, 9:16 portrait',
}

def pick_scene(idx, total):
    if idx < 4: return SCENES['hook']
    if idx >= total - 3: return SCENES['ending']
    # 7 角度轮换
    if idx in [4, 5]: return SCENES['birth']
    if idx in [6, 7]: return SCENES['youth']
    if idx == 8: return SCENES['marriage']
    if idx in [9, 10]: return SCENES['revolution']
    if idx in [11, 12]: return SCENES['cultural_revolution']
    if idx == 13: return SCENES['farm']
    if idx == 14: return SCENES['toilet']
    if idx == 15: return SCENES['teach']
    if idx == 16: return SCENES['old_age']
    return SCENES['hook']

q = chr(34)
img_ok = 0
t_start = time.time()
for i, txt in enumerate(parts):
    out = os.path.join(ai_dir, 'ai_' + str(i+1).zfill(3) + '.png')
    if os.path.exists(out) and os.path.getsize(out) > 10000:
        img_ok += 1
        continue
    scene = pick_scene(i, N)
    prompt = scene + ', ' + V6_BASE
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

# resize 1080x1920
from PIL import Image
frames_dir = os.path.join(WORK, 'frames_v6b')
os.makedirs(frames_dir, exist_ok=True)
for i in range(1, N+1):
    src = os.path.join(ai_dir, 'ai_' + str(i).zfill(3) + '.png')
    dst = os.path.join(frames_dir, 'frame_' + str(i).zfill(3) + '.jpg')
    if os.path.exists(src) and not os.path.exists(dst):
        img = Image.open(src).convert('RGB')
        if img.size != (1080, 1920):
            img = img.resize((1080, 1920), Image.LANCZOS)
        img.save(dst, quality=88)

# 合成
audio = os.path.join(WORK, 'audio_v6b.mp3')
r = subprocess.run(['ffprobe', '-v', 'quiet', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', audio], capture_output=True, text=True)
a_dur = float(r.stdout.strip())
per = a_dur / N
print('audio:', round(a_dur, 1), 's, per:', round(per, 2), 's', flush=True)
concat = os.path.join(WORK, 'concat_v6b.txt')
with open(concat, 'w', encoding='utf-8') as f:
    for i in range(1, N+1):
        fp = os.path.join(frames_dir, 'frame_' + str(i).zfill(3) + '.jpg')
        f.write('file ' + q + fp + q + '\n')
        f.write('duration ' + format(per, '.3f') + '\n')
    f.write('file ' + q + os.path.join(frames_dir, 'frame_' + str(N).zfill(3) + '.jpg') + q + '\n')
no_audio = os.path.join(WORK, 'noaudio_v6b.mp4')
subprocess.run(['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', concat, '-vsync', 'vfr', '-vf', 'scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black,setsar=1,fps=30', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-preset', 'fast', no_audio], capture_output=True, text=True, encoding='utf-8', errors='ignore')
final = os.path.join(DESK, 'guowanying_v6_' + time.strftime('%Y-%m-%d') + '_01.mp4')
subprocess.run(['ffmpeg', '-y', '-i', no_audio, '-i', audio, '-map', '0:v', '-map', '1:a', '-t', str(a_dur + 1), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', final], capture_output=True, text=True, encoding='utf-8', errors='ignore')
r = subprocess.run(['ffprobe', '-v', 'quiet', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', final], capture_output=True, text=True)
v_dur = float(r.stdout.strip() or 0)
print('=' * 60, flush=True)
print('FINAL:', final, flush=True)
print('duration:', round(v_dur, 1), 's,', os.path.getsize(final)//1024//1024, 'MB', flush=True)
print('v6 风格: low saturation film photography, 1930s-1980s Shanghai vintage', flush=True)