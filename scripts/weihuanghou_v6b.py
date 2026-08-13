# -*- coding: utf-8 -*-
"""weihuanghou_v6b.py: 韦皇后 v6 - max_tokens=16000 全本生成
- 主题: 唐朝韦皇后 (王立群读史记)
- 史官用四个字毁掉的女人, 1300 年后还她公道
- 14-15 段 segments
"""
import os, sys, json, asyncio, subprocess, edge_tts, http.client, ssl
sys.stdout.reconfigure(encoding='utf-8')
KEY = os.environ['MINIMAX_API_KEY']
WORK = r'C:\Users\Michael\Desktop\AI视频生成agent\AI视频生成Agent\tmp\weihuanghou_smoke'
ctx = ssl.create_default_context()

PROMPT = '''你是图书类短视频文案专家。题目: 史官用四个字毁掉的女人 - 唐朝韦皇后 (王立群读史记)。

硬性要求:
- 总字数 2200-2500 字 (7-8 分钟音频)
- 黄金 3-5 秒钩子: 4 句 (王立群/四个字毁掉/1300年/房州14年)
- 中段: 14-15 段干货, 每段 150-200 字
- 末尾转化: 6-8 句 (现代启示 + 互动)
- 口语化, 禁用 AI 腔, 适合中老年
- 必须基于历史事实, 输出**简体中文**

7 个核心角度 (每角度 2-3 段):
1. 出身: 京兆韦氏, 父亲韦玄贞, 嫁李显 (唐中宗, 武则天第三子)
2. 55 天皇帝: 683 年李显登基, 武则天一道诏书废为庐陵王
3. 流放房州 14 年: 湖北房县, 住破房吃糙米, 李显想自杀被韦氏救下 (获福无常, 早晚是一死)
4. 神龙政变复位: 705 年李显复位, 韦氏重为皇后, 立安乐公主
5. 干预朝政: 卖官鬻爵, 安乐公主野心 (皇太女)
6. 710 年毒杀中宗: 指控韦氏毒杀亲夫, 立李重茂, 自己当皇太后
7. 唐隆政变: 李隆基 (唐玄宗) + 太平公主, 杀韦氏 + 安乐公主, 1300 年骂名

核心论点: 史书"四个字"是 "牝鸡司晨" (女人当权), 但王立群认为她有苦衷 (房州 14 年救了丈夫), 不是完全坏的

输出严格 JSON 代码块 (注意: segments 每个 text 必须 150+ 字, 使用简体中文):
```json
{"hook":["...","...","...","..."], "segments":[{"seg_id":1,"role":"出身_xxx","text":"...(150+ 字 简体)..."}, ...14个...], "ending":["...","..."], "total_chars":N}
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
with open(os.path.join(WORK, 'script_v6b.json'), 'w', encoding='utf-8') as f:
    json.dump(script, f, ensure_ascii=False, indent=2)

# edge-tts 配音
async def gen():
    comm = edge_tts.Communicate(all_text, voice='zh-CN-YunyangNeural', rate='-5%')
    await comm.save(os.path.join(WORK, 'audio_v6b.mp3'))
asyncio.run(gen())
print('edge-tts done', flush=True)
r = subprocess.run(['ffprobe', '-v', 'quiet', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', os.path.join(WORK, 'audio_v6b.mp3')], capture_output=True, text=True)
a_dur = float(r.stdout.strip())
print('audio dur:', round(a_dur, 1), 's', flush=True)