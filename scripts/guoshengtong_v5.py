import os, sys, json, asyncio, subprocess, edge_tts, http.client, ssl, time
sys.stdout.reconfigure(encoding="utf-8")
KEY = "sk-api-OX_mBlqMpZ53OANcLTJnt6zYbc4oL7v-8T6Gl7sXyZTac7WmXP4TBX7KS1neIof-dm6ZtmawwjEebM7aw9_wgFq_YJhNv5hhGD-DpH94LrOUUNTUp80uNb0"
WORK = r"C:\Users\Michael\Desktop\AI视频生成agent\AI视频生成Agent\tmp\guoshengtong_smoke"
DESK = r"C:\Users\Michael\Desktop\二创出片"
ctx = ssl.create_default_context()

# 用 LLM 直接创作郭圣通全本 (2000-2500 字 = 8-9 分钟)
PROMPT = "你是图书类短视频文案专家。题目: 东汉第一位皇后郭圣通 - 汉光武帝背后的女人。\n\n要求:\n- 黄金 3-5 秒钩子: 4 句 (郭圣通出身/与光武帝关系)\n- 中段: 13-15 段干货, 共 2000-2500 字 (郭圣通的成长/婚姻/废后经历/处世智慧/对现代女性的启示)\n- 末尾转化: 6-8 句升华 (现代启示/互动)\n- 口语化, 禁用 AI 腔, 适合中老年\n- 必须基于历史事实 (郭圣通是汉光武帝刘秀第一任皇后, 真定王刘扬外孙女, 河北王郭家)\n- 必须包含具体事件: 秀郭联姻/真定王谋反/刘秀平定河北/郭圣通立后/郭圣通废后/阴丽华立后/太子刘强被废\n\n输出严格 JSON 代码块:\n```json\n{\"hook\":[\"...\",\"...\",\"...\",\"...\"], \"segments\":[{\"seg_id\":1,\"role\":\"钩子_xxx\",\"text\":\"...\"}, ...13个...], \"ending\":[\"...\",\"...\"], \"total_chars\":N}\n```"
conn = http.client.HTTPSConnection("api.minimaxi.com", context=ctx, timeout=300)
body = json.dumps({"model":"MiniMax-Text-01","max_tokens":8000,"messages":[{"role":"user","content":PROMPT}]}).encode("utf-8")
conn.request("POST","/anthropic/v1/messages",body=body,headers={"x-api-key":KEY,"anthropic-version":"2023-06-01","Content-Type":"application/json"})
r = conn.getresponse()
raw = r.read().decode("utf-8")
conn.close()
j = json.loads(raw)
if "content" not in j:
    print("ERR:", j)
    sys.exit(1)
text = j["content"][0]["text"]
import re
m = re.search(r"`json\s*(.+?)\s*`", text, re.DOTALL)
if not m:
    m = re.search(r"(\{[\s\S]+\})", text)
script = json.loads(m.group(1))
print("script:", script.get("total_chars"), "chars, hook:", len(script["hook"]), "segs:", len(script["segments"]), "end:", len(script["ending"]), flush=True)
with open(os.path.join(WORK, "script_v5.json"), "w", encoding="utf-8") as f:
    json.dump(script, f, ensure_ascii=False, indent=2)
print("saved", flush=True)

# edge-tts 合成全本
full_text = " ".join(list(script["hook"]) + [s["text"] for s in script["segments"]] + list(script["ending"]))
print("text:", len(full_text), "chars", flush=True)
async def gen():
    comm = edge_tts.Communicate(full_text, voice="zh-CN-YunyangNeural", rate="-5%")
    await comm.save(os.path.join(WORK, "audio_v5.mp3"))
asyncio.run(gen())
print("edge-tts done", flush=True)
r = subprocess.run(["ffprobe","-v","quiet","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1", os.path.join(WORK, "audio_v5.mp3")], capture_output=True, text=True)
a_dur = float(r.stdout.strip())
print("audio dur:", round(a_dur,1), "s (target 420s)", flush=True)
