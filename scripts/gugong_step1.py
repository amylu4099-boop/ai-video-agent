import os, sys, json, http.client, ssl, re
sys.stdout.reconfigure(encoding="utf-8")
KEY = os.environ["MINIMAX_API_KEY"]
WORK = r"C:\Users\Michael\Desktop\AI视频生成agent\AI视频生成Agent\tmp\gugong_smoke"
ctx = ssl.create_default_context()

PROMPT = "你是图书类短视频文案专家。题目: 整座故宫没有一间厕所,一万多人住在里面,住了将近 500 年。\n\n要求:\n- 黄金 3-5 秒钩子: 4 句 (故宫 + 厕所反问 + 1 万人 + 500 年)\n- 中段: 14 段干货, 共 2200-2400 字 (故宫规模/万人生活/厕所真相/古建智慧/营建法式/排水系统/防火/防震/紫禁城秘闻)\n- 末尾转化: 6-8 句\n- 口语化, 禁用 AI 腔\n- 必须包含: 故宫 72 万平米, 9999.5 间房 (传), 实际 8707 间, 明清 24 位皇帝, 红墙黄瓦, 金水河, 排水系统, 故宫猫, 太和殿 11 开间, 永乐十五年 1417 营建, 1420 年建成, 1925 年辟为博物院\n\n输出严格 JSON 代码块:\n```json\n{\"hook\":[\"...\"], \"segments\":[{\"seg_id\":1,\"role\":\"钩子_xxx\",\"text\":\"...(150+字)...\"}, ...14个...], \"ending\":[\"...\"], \"total_chars\":N}\n```"
conn = http.client.HTTPSConnection("api.minimaxi.com", context=ctx, timeout=300)
body = json.dumps({"model":"MiniMax-Text-01","max_tokens":16000,"messages":[{"role":"user","content":PROMPT}]}).encode("utf-8")
conn.request("POST","/anthropic/v1/messages",body=body,headers={"x-api-key":KEY,"anthropic-version":"2023-06-01","Content-Type":"application/json"})
r = conn.getresponse()
raw = r.read().decode("utf-8")
conn.close()
j = json.loads(raw)
if "content" not in j:
    print("ERR:", j); sys.exit(1)
text = j["content"][0]["text"]
m = re.search(r"`json\s*(.+?)\s*`", text, re.DOTALL)
if not m: m = re.search(r"(\{[\s\S]+\})", text)
script = json.loads(m.group(1))
print("script:", script.get("total_chars"), "chars, hook:", len(script["hook"]), "segs:", len(script["segments"]), "end:", len(script["ending"]), flush=True)
with open(os.path.join(WORK, "script.json"), "w", encoding="utf-8") as f:
    json.dump(script, f, ensure_ascii=False, indent=2)
print("saved", flush=True)
