# -*- coding: utf-8 -*-
"""qindaimiewang_v5b.py: 秦朝灭亡全本 v5 - max_tokens=16000 全本生成
- 总字数 2200-2500 字 (7-8 分钟)
- 4 句 hook + 14-15 段 segments + 6-8 句 ending
- 口语化, 禁用 AI 腔, 适合中老年
- 基于历史事实: 秦朝灭亡 / 子婴投降 / 项羽屠咸阳 / 巨鹿之战 / 刘邦建汉
"""
import os, sys, json, asyncio, subprocess, edge_tts, http.client, ssl
sys.stdout.reconfigure(encoding='utf-8')
KEY = os.environ['MINIMAX_API_KEY']
WORK = r'C:\Users\Michael\Desktop\AI视频生成agent\AI视频生成Agent\tmp\qindaimiewang_smoke'
ctx = ssl.create_default_context()

PROMPT = '''你是图书类短视频文案专家。题目: 秦朝是怎么灭亡的? - 中国历史上输得最干净的王朝。

硬性要求:
- 总字数 2200-2500 字 (7-8 分钟音频)
- 黄金 3-5 秒钩子: 4 句 (秦朝有多辉煌 / 皇族全灭 / 咸阳被毁 / 反思)
- 中段: 14-15 段干货, 每段 150-200 字, 内容要详尽
- 末尾转化: 6-8 句
- 口语化, 禁用 AI 腔, 适合中老年
- 必须基于历史事实: 秦朝是中国第一个大一统王朝; 秦始皇统一六国; 秦二世胡亥; 赵高指鹿为马; 大泽乡起义陈胜吴广; 巨鹿之战项羽破釜沉舟; 秦王子婴投降; 项羽屠咸阳火烧阿房宫; 刘邦约法三章; 汉朝建立文景之治
- 必须包含具体事件: 横扫六国一统天下 / 陈胜吴广揭竿而起 / 项羽破釜沉舟 / 子婴投降被项羽所杀 / 项羽屠咸阳 / 约法三章 / 休养生息

输出严格 JSON 代码块 (注意: segments 每个 text 不能太短, 必须 150+ 字):
```json
{"hook":["...","...","...","..."], "segments":[{"seg_id":1,"role":"开篇_xxx","text":"...(150+ 字)..."}, ...14个...], "ending":["...","..."], "total_chars":N}
```'''

conn = http.client.HTTPSConnection('api.minimaxi.com', context=ctx, timeout=600)
body = json.dumps({
    'model': 'MiniMax-Text-01',
    'max_tokens': 16000,
    'messages': [{'role': 'user', 'content': PROMPT}]
}).encode('utf-8')
conn.request('POST', '/anthropic/v1/messages', body=body, headers={
    'x-api-key': KEY,
    'anthropic-version': '2023-06-01',
    'Content-Type': 'application/json'
})
r = conn.getresponse()
raw = r.read().decode('utf-8')
conn.close()
j = json.loads(raw)
if 'content' not in j:
    print('ERR:', j)
    sys.exit(1)
text = j['content'][0]['text']
import re
m = re.search(r'`json\s*(.+?)\s*`', text, re.DOTALL)
if not m:
    m = re.search(r'(\{[\s\S]+\})', text)
script = json.loads(m.group(1))
hook_text = ' '.join(script['hook'])
seg_text = ' '.join(s['text'] for s in script['segments'])
end_text = ' '.join(script['ending'])
all_text = hook_text + ' ' + seg_text + ' ' + end_text
print('hook:', len(hook_text), 'segs:', len(script['segments']), 'end:', len(end_text), flush=True)
print('total:', len(all_text), 'chars', flush=True)
print('expected audio:', round(len(all_text)/285*60, 1), 's', flush=True)
with open(os.path.join(WORK, 'script_v5b.json'), 'w', encoding='utf-8') as f:
    json.dump(script, f, ensure_ascii=False, indent=2)

# edge-tts 合成全本 (v5 标准 rate=-5%)
async def gen():
    comm = edge_tts.Communicate(all_text, voice='zh-CN-YunyangNeural', rate='-5%')
    await comm.save(os.path.join(WORK, 'audio_v5b.mp3'))
asyncio.run(gen())
print('edge-tts done', flush=True)
r = subprocess.run(['ffprobe', '-v', 'quiet', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', os.path.join(WORK, 'audio_v5b.mp3')], capture_output=True, text=True)
a_dur = float(r.stdout.strip())
print('audio dur:', round(a_dur, 1), 's', flush=True)