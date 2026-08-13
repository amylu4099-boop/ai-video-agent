# -*- coding: utf-8 -*-
"""guowanying_v6b.py: 郭婉莹 v6 - max_tokens=16000 全本生成
- 主题: 民国最后贵族郭婉莹 - 从云端跌到泥里,从未弯过腰
- 14-15 段 segments (单人物 7 个角度)
- 2200-2500 字
- v6 配图: 低饱和胶片质感 + 民国上海色调
"""
import os, sys, json, asyncio, subprocess, edge_tts, http.client, ssl
sys.stdout.reconfigure(encoding='utf-8')
KEY = os.environ['MINIMAX_API_KEY']
WORK = r'C:\Users\Michael\Desktop\AI视频生成agent\AI视频生成Agent\tmp\guowanying_smoke'
ctx = ssl.create_default_context()

PROMPT = '''你是图书类短视频文案专家。题目: 民国最后贵族 - 郭婉莹 (1909-1998)。

硬性要求:
- 总字数 2200-2500 字 (7-8 分钟音频)
- 黄金 3-5 秒钩子: 4 句 (60岁刷马桶 / 永安百货千金 / 猪圈默写莎士比亚 / 89岁没给中国人丢脸)
- 中段: 14-15 段干货, 每段 150-200 字, 详尽呈现郭婉莹一生
- 末尾转化: 6-8 句 (现代启示 + 互动)
- 口语化, 禁用 AI 腔, 适合中老年
- 必须基于历史事实, 输出**简体中文** (不要繁体字)

7 个核心角度 (每角度 2-3 段):
1. 出身: 1909 生于澳大利亚悉尼, 父亲郭标 (孙中山好友, 永安百货创始人), 6岁回上海
2. 少女: 永安百货顶楼公寓, 中西女塾, 圣约翰大学, 见过英国皇使, 谈钢琴穿名牌
3. 婚嫁: 拒绝黄金聘礼 (我不要一个不爱的人), 嫁吴中一 (林则徐后人, 清华毕业), 但丈夫赌博败光家产
4. 转折: 解放初捐股份给国家, 1957丈夫入狱病逝, 一滴泪没掉, 第二天送女儿上幼儿园
5. 文革: 自己被带走关93天, 出狱后去农场住草棚, 女儿问她疼不疼, 她说"人可以疼但不能倒"
6. 51岁: 回上海刷公厕马桶, 老太太羞辱她"郭家大小姐今天也有今天", 她腰板挺直继续刷
7. 80年代+晚年: 回大学教英文, 89岁安详离世, 临终"我这辈子没有给中国人丢脸", 遗产捐希望工程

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