import os, sys, json, urllib.request, ssl, base64, time
sys.stdout.reconfigure(encoding="utf-8")
KEY = "sk-api-OX_mBlqMpZ53OANcLTJnt6zYbc4oL7v-8T6Gl7sXyZTac7WmXP4TBX7KS1neIof-dm6ZtmawwjEebM7aw9_wgFq_YJhNv5hhGD-DpH94LrOUUNTUp80uNb0"
ctx = ssl.create_default_context()

# 读 prompt
with open(r"C:\Users\Michael\Desktop\AI视频生成agent\AI视频生成Agent\tmp\zuibishixiuli_smoke\rewrite_v1.json", encoding="utf-8") as f:
    d = json.load(f)
parts = []
for h in d["hook"]:
    parts.append(("hook", h))
for i, s in enumerate(d["segments"], 1):
    parts.append((s["role"], s["text"]))
for e in d["ending"]:
    parts.append(("ending", e))

# 通用古风 prompt (基于闭嘴是修行风格)
BASE_STYLE = "Chinese ancient ink painting style, Song Dynasty scholar scene, figures in traditional hanfu robes, warm candlelight, wooden table with tea set, red lanterns, pine trees, bamboo forest, distant mountains in mist, ancient Chinese courtyard architecture, decorative golden border, photorealistic Chinese traditional painting, 8k, cinematic lighting"

# 主题: hook/ending -> 室内宴会场景
#       segments -> 各种生活智慧场景
def make_prompt(role, text):
    role_prompts = {
        "hook": "indoor banquet hall scene with elderly scholars sitting around a candlelit table, drinking tea, having deep philosophical conversation",
        "ending": "elderly teacher in traditional robes giving final wisdom to younger students, parting farewell at temple gate",
    }
    if role in role_prompts:
        scene = role_prompts[role]
    elif "中段_第一句" in role or "具体案例" in role:
        scene = "ancient scholar sharing wisdom with younger person on a stone bench, pine trees behind, soft sunset light"
    elif "总结" in role or "回应" in role:
        scene = "three people walking on ancient stone bridge over flowing water, autumn leaves falling, deep philosophical moment"
    else:
        scene = "ancient Chinese scholar sitting under old tree, reading bamboo scroll, mountain view background"
    return scene + ", " + BASE_STYLE

out_dir = r"C:\Users\Michael\Desktop\AI视频生成agent\AI视频生成Agent\tmp\zuibishixiuli_smoke\ai_images"
os.makedirs(out_dir, exist_ok=True)

print("=" * 60, flush=True)
print("开始生成 26 张闭嘴是修行风格古风图", flush=True)
print("=" * 60, flush=True)
ok = 0
fail = 0
t_start = time.time()
for idx, (role, text) in enumerate(parts):
    out_path = os.path.join(out_dir, f"ai_{idx+1:03d}.png")
    if os.path.exists(out_path) and os.path.getsize(out_path) > 10000:
        ok += 1
        print(f"[{idx+1:02d}/26] skip (exists, {os.path.getsize(out_path)//1024}KB)", flush=True)
        continue
    prompt = make_prompt(role, text)
    body = json.dumps({
        "model": "image-01",
        "prompt": prompt,
        "width": 1024,
        "height": 1024,
        "n": 1,
        "response_format": "base64"
    }).encode("utf-8")
    req = urllib.request.Request("https://api.minimaxi.com/v1/image_generation", data=body, headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
    t0 = time.time()
    try:
        r = urllib.request.urlopen(req, context=ctx, timeout=300)
        d_resp = json.loads(r.read())
        status = d_resp.get("base_resp", {}).get("status_code")
        if status != 0:
            print(f"[{idx+1:02d}/26] FAIL status={status} msg={d_resp.get('base_resp', {}).get('status_msg')}", flush=True)
            fail += 1
            continue
        data = d_resp.get("data", {})
        b64_list = data.get("image_base64", [])
        if not b64_list:
            print(f"[{idx+1:02d}/26] FAIL no image_base64 in data", flush=True)
            fail += 1
            continue
        img = base64.b64decode(b64_list[0])
        with open(out_path, "wb") as f:
            f.write(img)
        ok += 1
        print(f"[{idx+1:02d}/26] OK {len(img)//1024}KB {round(time.time()-t0,1)}s role={role[:8]}", flush=True)
    except Exception as e:
        print(f"[{idx+1:02d}/26] ERR: {e}", flush=True)
        fail += 1

total = time.time() - t_start
print("=" * 60, flush=True)
print(f"DONE: {ok} ok, {fail} fail, total {round(total/60,1)} min", flush=True)
