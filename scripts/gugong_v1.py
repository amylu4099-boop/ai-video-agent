import os, sys, json, asyncio, subprocess, edge_tts, http.client, ssl, time
sys.stdout.reconfigure(encoding="utf-8")
KEY = "sk-api-OX_mBlqMpZ53OANcLTJnt6zYbc4oL7v-8T6Gl7sXyZTac7WmXP4TBX7KS1neIof-dm6ZtmawwjEebM7aw9_wgFq_YJhNv5hhGD-DpH94LrOUUNTUp80uNb0"
WORK = r"C:\Users\Michael\Desktop\AI视频生成agent\AI视频生成Agent\tmp\gugong_smoke"
DESK = r"C:\Users\Michael\Desktop\二创出片"
ZIP = r"C:\Users\Michael\Downloads\视频号图书带货\对标\整座故宫没有一间厕所，一万多人住在里面，住了将近500年。 #故宫博物院 #古建筑智慧 #紫禁城秘闻 #中华文化 #营建法式_.zip"
BMP3 = r"C:\Users\Michael\gugong_zip\bgm.mp3"
COVER = r"C:\Users\Michael\gugong_zip\1.jpg"
ctx = ssl.create_default_context()
os.makedirs(WORK, exist_ok=True)

# Step 1: 写文案 prompt (2500 字, 故宫 500 年 + 厕所 + 古建智慧)
PROMPT = "你是图书类短视频文案专家。题目: 整座故宫没有一间厕所,一万多人住在里面,住了 500 年。\n\n要求:\n- 黄金 3-5 秒钩子: 4 句 (故宫 + 厕所反问 + 1 万人 + 500 年)\n- 中段: 14 段干货, 共 2200-2400 字 (故宫规模/万人生活/厕所真相/古建智慧/营建法式/排水系统/防火/防震/紫禁城秘闻)\n- 末尾转化: 6-8 句 (古建智慧 + 互动 + 升华)\n- 口语化, 禁用 AI 腔, 适合中老年\n- 必须包含具体事实: 故宫占地 72 万平米, 9999.5 间房 (传), 实际 8707 间, 明清 24 位皇帝, 红墙黄瓦, 金水河, 排水系统, 故宫猫, 太和殿 11 开间\n- 历史细节: 永乐十五年(1417) 朱棣 营建, 1420 年建成, 1925 年辟为博物院\n\n输出严格 JSON 代码块:\n```json\n{\"hook\":[\"...\",...], \"segments\":[{\"seg_id\":1,\"role\":\"钩子_xxx\",\"text\":\"...(150+ 字)...\"}, ...14个...], \"ending\":[\"...\",...], \"total_chars\":N}\n```"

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
if not m: m = re.search(r"(\{[\s\S]+\})", text)
script = json.loads(m.group(1))
print("script:", script.get("total_chars"), "chars, hook:", len(script["hook"]), "segs:", len(script["segments"]), "end:", len(script["ending"]), flush=True)
with open(os.path.join(WORK, "script.json"), "w", encoding="utf-8") as f:
    json.dump(script, f, ensure_ascii=False, indent=2)

# Step 2: edge-tts
full_text = " ".join(list(script["hook"]) + [s["text"] for s in script["segments"]] + list(script["ending"]))
print("text:", len(full_text), "chars", flush=True)
async def gen():
    comm = edge_tts.Communicate(full_text, voice="zh-CN-YunyangNeural", rate="-5%")
    await comm.save(os.path.join(WORK, "audio.mp3"))
asyncio.run(gen())
print("edge-tts done", flush=True)
r = subprocess.run(["ffprobe","-v","quiet","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1", os.path.join(WORK, "audio.mp3")], capture_output=True, text=True)
a_dur = float(r.stdout.strip())
print("audio:", round(a_dur,1), "s", flush=True)

# Step 3: AI 古风图 (故宫/紫禁城主题, 9:16)
N = len(script["hook"]) + len(script["segments"]) + len(script["ending"])
print("N:", N, "frames", flush=True)
W, H = 1024, 1820
ai_dir = os.path.join(WORK, "ai_imgs")
os.makedirs(ai_dir, exist_ok=True)
BASE = "Chinese ancient Forbidden City imperial palace interior, red walls and golden roofs, ornate carved wooden columns, red silk drapery, golden dragon phoenix, vermilion pillars, dragon throne, ancient courtyard with stone pavement, dramatic cinematic lighting, photorealistic traditional Chinese painting, vertical portrait 9:16 composition"
ROLE = {
    "hook": "Forbidden City grand entrance, red walls with golden roofs, ornate wooden gate, imperial dragon carvings, dramatic golden hour lighting, 9:16 portrait",
    "mid": "ancient Chinese palace interior with red pillars and dragon throne, golden lanterns hanging, traditional wood carving, soft warm lighting, 9:16 portrait",
    "end": "Forbidden City rooftop at sunset, golden roofs glowing, red walls stretching into distance, traditional Chinese architecture, dramatic golden light, 9:16 portrait",
}
img_ok = 0
t_start = time.time()
for i in range(N):
    out = os.path.join(ai_dir, "ai_" + str(i+1).zfill(3) + ".png")
    if os.path.exists(out) and os.path.getsize(out) > 10000:
        img_ok += 1
        continue
    if i < 4: scene = ROLE["hook"]
    elif i >= N - 2: scene = ROLE["end"]
    else: scene = ROLE["mid"]
    body = json.dumps({"model":"image-01","prompt":scene + ", " + BASE,"width":W,"height":H,"n":1,"response_format":"base64"}).encode("utf-8")
    req = urllib.request.Request("https://api.minimaxi.com/v1/image_generation", data=body, headers={"Authorization":"Bearer " + KEY, "Content-Type":"application/json"})
    t0 = time.time()
    try:
        r = urllib.request.urlopen(req, context=ctx, timeout=300)
        d = json.loads(r.read())
        b64 = d.get("data",{}).get("image_base64",[])
        if b64:
            img = base64.b64decode(b64[0])
            with open(out, "wb") as f: f.write(img)
            img_ok += 1
            if (i+1) % 5 == 0:
                print(f"  img {i+1}/{N} OK {round(time.time()-t0,1)}s", flush=True)
    except Exception as e:
        print(f"  img {i+1} FAIL {str(e)[:80]}", flush=True)
print("images done:", img_ok, "/", N, round((time.time()-t_start)/60, 1), "min", flush=True)

# Step 4: 合成 frames + 视频
from PIL import Image
frames_dir = os.path.join(WORK, "frames")
os.makedirs(frames_dir, exist_ok=True)
for i in range(1, N+1):
    src = os.path.join(ai_dir, "ai_" + str(i).zfill(3) + ".png")
    dst = os.path.join(frames_dir, "frame_" + str(i).zfill(3) + ".jpg")
    if os.path.exists(src) and not os.path.exists(dst):
        img = Image.open(src).convert("RGB")
        if img.size != (1080, 1920): img = img.resize((1080, 1920), Image.LANCZOS)
        img.save(dst, quality=88)
q = chr(34)
per = a_dur / N
concat = os.path.join(WORK, "concat.txt")
with open(concat, "w", encoding="utf-8") as f:
    for i in range(1, N+1):
        fp = os.path.join(frames_dir, "frame_" + str(i).zfill(3) + ".jpg")
        f.write("file " + q + fp + q + "\n")
        f.write("duration " + format(per, ".3f") + "\n")
    f.write("file " + q + os.path.join(frames_dir, "frame_" + str(N).zfill(3) + ".jpg") + q + "\n")
no_audio = os.path.join(WORK, "noaudio.mp4")
subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",concat,"-vsync","vfr","-vf","scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black,setsar=1,fps=30","-c:v","libx264","-pix_fmt","yuv420p","-preset","fast",no_audio], capture_output=True, text=True, encoding="utf-8", errors="ignore")
final = os.path.join(DESK, "gugong_v1_" + time.strftime("%Y-%m-%d") + "_01.mp4")
subprocess.run(["ffmpeg","-y","-i",no_audio,"-i",os.path.join(WORK,"audio.mp3"),"-map","0:v","-map","1:a","-t",str(a_dur+1),"-c:v","copy","-c:a","aac","-b:a","192k",final], capture_output=True, text=True, encoding="utf-8", errors="ignore")
r = subprocess.run(["ffprobe","-v","quiet","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1", final], capture_output=True, text=True)
v_dur = float(r.stdout.strip() or 0)
print("=" * 60, flush=True)
print("FINAL:", final, flush=True)
print("duration:", round(v_dur,1), "s,", os.path.getsize(final)//1024//1024, "MB", flush=True)
print("=" * 60, flush=True)
