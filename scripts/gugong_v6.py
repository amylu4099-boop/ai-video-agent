# -*- coding: utf-8 -*-
import os, sys, json, asyncio, subprocess, urllib.request, ssl, base64, time
sys.stdout.reconfigure(encoding='utf-8')
KEY = os.environ['MINIMAX_API_KEY']
WORK = r'C:\Users\Michael\Desktop\AI视频生成agent\AI视频生成Agent\tmp\gugong_smoke'
DESK = r'C:\Users\Michael\Desktop\二创出片'
os.makedirs(WORK, exist_ok=True)
ctx = ssl.create_default_context()
PROMPT = '你是图书类短视频文案专家。题目: 整座故宫没有一间厕所,一万多人住在里面,住了将近500年。\n\n要求:\n- 黄金 3-5 秒钩子: 4 句 (故宫震撼事实)\n- 中段: 14-15 段干货, 每段 150-200 字 (故宫建筑智慧/排水系统/取暖/防火/供水/古建筑工艺/紫禁城风水)\n- 末尾转化: 6-8 句升华 (现代启示/互动)\n- 口语化, 禁用 AI 腔, 适合中老年\n- 必须基于历史事实: 故宫 1420 年建成, 占地 72 万平方米, 9999.5 间房 (传), 明清两代 24 位皇帝, 一万多人 (宫人/太监/宫女/侍卫)\n- 排水: 雨水 → 沟渠 → 内金水河 → 护城河 (完整故宫排水系统, 600 年不涝)\n- 取暖: 火炕/暖阁/炭火盆\n- 防火: 门海/太平缸/防火砖\n\n输出严格 JSON 代码块 (segments text 150+ 字):\n```json\n{\"hook\":[...], \"segments\":[{\"seg_id\":1,\"role\":\"钩子_xxx\",\"text\":\"...\"}, ...14个...], \"ending\":[...], \"total_chars\":N}\n```'
import http.client
conn = http.client.HTTPSConnection('api.minimaxi.com', context=ctx, timeout=600)
body = json.dumps({'model':'MiniMax-Text-01','max_tokens':16000,'messages':[{'role':'user','content':PROMPT}]}).encode('utf-8')
conn.request('POST','/anthropic/v1/messages',body,headers={'x-api-key':KEY,'anthropic-version':'2023-06-01','Content-Type':'application/json'})
r = conn.getresponse(); raw = r.read().decode('utf-8'); conn.close()
j = json.loads(raw)
text = j['content'][0]['text']
import re
m = re.search(r'`json\s*(.+?)\s*`', text, re.DOTALL)
if not m: m = re.search(r'(\{[\s\S]+\})', text)
script = json.loads(m.group(1))
hook_t = ' '.join(script['hook'])
seg_t = ' '.join(s['text'] for s in script['segments'])
end_t = ' '.join(script['ending'])
full_t = hook_t + ' ' + seg_t + ' ' + end_t
print('hook:', len(hook_t), 'segs:', len(script['segments']), 'end:', len(end_t), 'total:', len(full_t), flush=True)
with open(os.path.join(WORK, 'script_v6.json'), 'w', encoding='utf-8') as f:
    json.dump(script, f, ensure_ascii=False, indent=2)
async def gen():
    comm = edge_tts.Communicate(full_t, voice='zh-CN-YunyangNeural', rate='-5%')
    await comm.save(os.path.join(WORK, 'audio_v6.mp3'))
asyncio.run(gen())
r = subprocess.run(['ffprobe','-v','quiet','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1', os.path.join(WORK, 'audio_v6.mp3')], capture_output=True, text=True)
a_dur = float(r.stdout.strip())
print('audio:', round(a_dur,1), 's', flush=True)
with open(os.path.join(WORK, 'script_v6.json'), encoding='utf-8') as f:
    script = json.load(f)
parts = list(script['hook']) + [s['text'] for s in script['segments']] + list(script['ending'])
N = len(parts)
print('parts:', N, flush=True)
