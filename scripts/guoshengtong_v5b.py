import os, sys, json, asyncio, subprocess, edge_tts, http.client, ssl, time
sys.stdout.reconfigure(encoding="utf-8")
KEY = "sk-api-OX_mBlqMpZ53OANcLTJnt6zYbc4oL7v-8T6Gl7sXyZTac7WmXP4TBX7KS1neIof-dm6ZtmawwjEebM7aw9_wgFq_YJhNv5hhGD-DpH94LrOUUNTUp80uNb0"
WORK = r"C:\Users\Michael\Desktop\AI视频生成agent\AI视频生成Agent\tmp\guoshengtong_smoke"
ctx = ssl.create_default_context()

PROMPT = "你是图书类短视频文案专家。题目: 东汉第一位皇后郭圣通 - 汉光武帝背后的女人。\n\n硬性要求:\n- 总字数 2200-2500 字 (7-8 分钟音频)\n- 黄金 3-5 秒钩子: 4 句\n- 中段: 14-15 段干货, 每段 150-200 字, 内容要详尽 (郭圣通出身/与光武帝联姻/废后经历/处世智慧/对现代女性的启示)\n- 末尾转化: 6-8 句\n- 口语化, 禁用 AI 腔, 适合中老年\n- 必须基于历史事实: 郭圣通是真定王刘扬外孙女, 河北王郭家, 刘秀第二任皇后 (第一任是阴丽华); 秀郭联姻; 助刘秀平定河北; 公元 39 年立为皇后; 公元 41 年因宠衰失位; 儿子刘强被废太子; 阴丽华继后; 郭后善终\n\n输出严格 JSON 代码块 (注意: segments 每个 text 不能太短, 必须 150+ 字):\n```json\n{\"hook\":[\"...\",...], \"segments\":[{\"seg_id\":1,\"role\":\"钩子_xxx\",\"text\":\"...(150+ 字)...\"}, ...14个...], \"ending\":[\"...\",...], \"total_chars\":N}\n```"
conn = http.client.HTTPSConnection("api.minimaxi.com", context=ctx, timeout=600)
body = json.dumps({"model":"MiniMax-Text-01","max_tokens":16000,"messages":[{"role":"user","content":PROMPT}]}).encode("utf-8")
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
hook_text = " ".join(script["hook"])
seg_text = " ".join(s["text"] for s in script["segments"])
end_text = " ".join(script["ending"])
all_text = hook_text + " " + seg_text + " " + end_text
print("hook:", len(hook_text), "segs:", len(script["segments"]), "end:", len(end_text), flush=True)
print("total:", len(all_text), "chars", flush=True)
print("expected audio:", round(len(all_text)/285*60, 1), "s", flush=True)
with open(os.path.join(WORK, "script_v5b.json"), "w", encoding="utf-8") as f:
    json.dump(script, f, ensure_ascii=False, indent=2)

# edge-tts
async def gen():
    comm = edge_tts.Communicate(all_text, voice="zh-CN-YunyangNeural", rate="-5%")
    await comm.save(os.path.join(WORK, "audio_v5b.mp3"))
asyncio.run(gen())
print("edge-tts done", flush=True)
r = subprocess.run(["ffprobe","-v","quiet","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1", os.path.join(WORK, "audio_v5b.mp3")], capture_output=True, text=True)
a_dur = float(r.stdout.strip())
print("audio dur:", round(a_dur,1), "s", flush=True)
