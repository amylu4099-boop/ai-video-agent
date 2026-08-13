import urllib.request, ssl, json, base64, os, time, subprocess
from PIL import Image
KEY = "sk-api-OX_mBlqMpZ53OANcLTJnt6zYbc4oL7v-8T6Gl7sXyZTac7WmXP4TBX7KS1neIof-dm6ZtmawwjEebM7aw9_wgFq_YJhNv5hhGD-DpH94LrOUUNTUp80uNb0"
ctx = ssl.create_default_context()
work = r"C:\Users\Michael\Desktop\AI视频生成agent\AI视频生成Agent\tmp\guoshengtong_smoke"
DESK = r"C:\Users\Michael\Desktop\二创出片"

BASE_STYLE = "Chinese ancient Han Dynasty imperial painting, palace scenes with elegant empress in traditional hanfu robes, golden phoenix crown, imperial palace interior with carved wooden screens, red silk drapery, candlelight, jade ornaments, dramatic cinematic lighting, photorealistic traditional Chinese painting, vertical portrait 9:16 composition"
ROLE_HOOK = "ancient Han Dynasty palace interior, empress in golden phoenix crown and red imperial hanfu robes sitting on throne, dramatic candlelight, ornate wooden carved screens, 9:16 portrait"
ROLE_MID = "ancient empress figure in hanfu robes walking through palace corridor, carved wooden columns, soft daylight, 9:16 portrait"
ROLE_END = "elderly empress figure in traditional hanfu standing at palace balcony overlooking imperial garden, sunset golden light, farewell scene, 9:16 portrait"

MISSING = [18, 20, 21, 22, 23, 24, 25, 26]
print("generating missing", MISSING, flush=True)
for idx in MISSING:
    out = work + chr(92) + chr(92) + "ai_imgs" + chr(92) + chr(92) + "ai_" + str(idx).zfill(3) + ".png"
    if idx < 4: scene = ROLE_HOOK
    elif idx >= 26 - 2: scene = ROLE_END
    else: scene = ROLE_MID
    prompt = scene + ", " + BASE_STYLE
    body = json.dumps({"model":"image-01","prompt":prompt,"width":1024,"height":1820,"n":1,"response_format":"base64"}).encode("utf-8")
    req = urllib.request.Request("https://api.minimaxi.com/v1/image_generation", data=body, headers={"Authorization":"Bearer " + KEY, "Content-Type":"application/json"})
    t0 = time.time()
    try:
        r = urllib.request.urlopen(req, context=ctx, timeout=300)
        d = json.loads(r.read())
        status = d.get("base_resp",{}).get("status_code")
        if status != 0:
            print("  img", idx, "status", status, "msg", d.get("base_resp",{}).get("status_msg"), flush=True)
            continue
        b64 = d.get("data",{}).get("image_base64",[])
        if not b64:
            print("  img", idx, "no b64", flush=True)
            continue
        img = base64.b64decode(b64[0])
        with open(out, "wb") as f: f.write(img)
        print("  img", idx, "OK", len(img)//1024, "KB", round(time.time()-t0,1), "s", flush=True)
    except Exception as e:
        print("  img", idx, "ERR", str(e)[:80], flush=True)

ai_dir = work + chr(92) + chr(92) + "ai_imgs"
files = sorted([f for f in os.listdir(ai_dir) if f.startswith("ai_")])
valid = [f for f in files if os.path.getsize(os.path.join(ai_dir, f)) > 10000]
print("valid ai:", len(valid), "/ 26")

frames_dir = work + chr(92) + chr(92) + "frames"
os.makedirs(frames_dir, exist_ok=True)
for i in range(1, 27):
    src = os.path.join(ai_dir, "ai_" + str(i).zfill(3) + ".png")
    dst = os.path.join(frames_dir, "frame_" + str(i).zfill(3) + ".jpg")
    if os.path.exists(src) and not os.path.exists(dst):
        img = Image.open(src).convert("RGB")
        if img.size != (1080, 1920): img = img.resize((1080, 1920), Image.LANCZOS)
        img.save(dst, quality=88)

ff = sorted([f for f in os.listdir(frames_dir) if f.startswith("frame_")])
print("frames:", len(ff))

audio = work + chr(92) + chr(92) + "audio_full.wav"
r = subprocess.run(["ffprobe","-v","quiet","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1", audio], capture_output=True, text=True)
a_dur = float(r.stdout.strip())
N = 26
per = a_dur / N
concat = work + chr(92) + chr(92) + "concat.txt"
with open(concat, "w", encoding="utf-8") as f:
    for i in range(1, N+1):
        fp = os.path.join(frames_dir, "frame_" + str(i).zfill(3) + ".jpg").replace(chr(92), chr(92)*2)
        f.write("file '" + fp + "'\n")
        f.write("duration " + format(per, ".3f") + "\n")
    fp_last = os.path.join(frames_dir, "frame_" + str(N).zfill(3) + ".jpg").replace(chr(92), chr(92)*2)
    f.write("file '" + fp_last + "'\n")
no_audio = work + chr(92) + chr(92) + "noaudio.mp4"
subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",concat,"-vsync","vfr","-vf","scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black,setsar=1,fps=30","-c:v","libx264","-pix_fmt","yuv420p","-preset","fast",no_audio], capture_output=True, text=True, encoding="utf-8", errors="ignore")
final_mp4 = os.path.join(DESK, "guoshengtong_v1_2026-08-12_01.mp4")
subprocess.run(["ffmpeg","-y","-i",no_audio,"-i",audio,"-map","0:v","-map","1:a","-t",str(a_dur+1),"-c:v","copy","-c:a","aac","-b:a","192k",final_mp4], capture_output=True, text=True, encoding="utf-8", errors="ignore")
r = subprocess.run(["ffprobe","-v","quiet","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1", final_mp4], capture_output=True, text=True)
v_dur = float(r.stdout.strip() or 0)
print("FINAL:", final_mp4, round(v_dur,1), "s,", os.path.getsize(final_mp4)//1024//1024, "MB")
