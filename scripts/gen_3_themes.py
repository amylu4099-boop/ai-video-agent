# -*- coding: utf-8 -*-
"""gen_3_themes.py: 用 MiniMax-Text-01 生成 3 个不同方向的中老年情感短文案"""
import os, sys, json, http.client, ssl
sys.stdout.reconfigure(encoding="utf-8")
os.environ["PYTHONIOENCODING"] = "utf-8"

KEY = os.environ["MINIMAX_API_KEY"]
BASE = os.environ.get("MINIMAX_BASE_URL", "https://api.minimaxi.com").replace("https://","")

THEMES = [
    {
        "id": "sample_1_grandchildren",
        "title": "隔代亲-爷爷奶奶的智慧",
        "direction": "中老年情感:隔代亲",
        "hook": "你知道为什么爷爷奶奶最疼孙子吗？不是因为血缘,是因为他们懂得一个道理。",
    },
    {
        "id": "sample_2_marriage",
        "title": "婚姻-老伴的陪伴",
        "direction": "中老年情感:老伴相处",
        "hook": "结婚三十年,才知道老伴才是你真正的福气。年轻时不懂,现在才明白。",
    },
    {
        "id": "sample_3_friendship",
        "title": "朋友-断舍离",
        "direction": "中老年情感:朋友圈",
        "hook": "人到六十才看明白:不是所有朋友都要联系,有些人该删就删了。",
    },
]

PROMPT = """你是图书类短视频文案专家。请按以下要求创作:
1. 黄金 3-5 秒钩子:已给定,一字不动,放在最前
2. 中段 (10-12 段, 共 1500-1800 字): 关于【{direction}】的深度干货,口语化、有具体场景、贴近中老年生活
3. 末尾转化闭环 (6-8 句): 互动引导 + 升华金句,不要带货

输出严格 JSON:
```json
{{
  "hook": ["原句1", "原句2", "原句3", "原句4"],
  "segments": [{{"seg_id": 1, "text": "..."}}, ...12个...],
  "ending": ["..."],
  "total_chars": N
}}
```
"""

out_dir = r"C:\Users\Michael\Desktop\AI视频生成agent\AI视频生成Agent\tmp\zuibishixiuli_smoke"
os.makedirs(out_dir, exist_ok=True)
results = []

for theme in THEMES:
    user_msg = (
        "给定黄金钩子 (一字不动):\n"
        + "\n".join(['"' + theme["hook"] + '"'])
        + "\n\n方向: " + theme["direction"]
        + "\n\n请按要求创作完整文案。"
    )
    body = json.dumps({
        "model": "MiniMax-Text-01",
        "max_tokens": 4500,
        "messages": [{"role":"user","content": PROMPT.format(direction=theme["direction"]) + "\n\n" + user_msg}]
    }, ensure_ascii=False).encode("utf-8")
    print("=== generate:", theme["id"], "===", flush=True)
    conn = http.client.HTTPSConnection(BASE, context=ssl.create_default_context(), timeout=180)
    conn.request("POST", "/anthropic/v1/messages", body=body, headers={
        "Content-Type":"application/json",
        "x-api-key": KEY,
        "anthropic-version": "2023-06-01"
    })
    r = conn.getresponse()
    raw = r.read().decode("utf-8")
    conn.close()
    j = json.loads(raw)
    if "content" not in j:
        print("ERR:", json.dumps(j, ensure_ascii=False)[:500], flush=True)
        continue
    text = j["content"][0]["text"]
    # 提取 JSON
    import re
    m = re.search(r"`json\s*(.+?)\s*`", text, re.DOTALL)
    if not m:
        print("no json block, skip", flush=True)
        continue
    data = json.loads(m.group(1))
    data["theme_id"] = theme["id"]
    data["theme_title"] = theme["title"]
    data["direction"] = theme["direction"]
    fp = os.path.join(out_dir, "sample_" + theme["id"] + ".json")
    with open(fp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("  -> saved", fp, "chars:", data.get("total_chars"), flush=True)
    results.append(theme["id"])

print("=== DONE, generated:", results, flush=True)
