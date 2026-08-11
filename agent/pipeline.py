"""
agent/pipeline.py - 12 步流水线封装
Usage:
    python agent/pipeline.py --video=PATH --direction=TEXT --voice=ID --mode=smoke
"""
import os, sys, argparse
sys.stdout.reconfigure(encoding="utf-8")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJ_DIR = os.path.dirname(SCRIPT_DIR)
SCRIPTS = os.path.join(PROJ_DIR, "scripts")
sys.path.insert(0, SCRIPTS)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--video", required=True, help="对标视频路径")
    p.add_argument("--direction", required=True, help="一句话方向")
    p.add_argument("--voice", default="zhibushi_xiuli_wangliqun")
    p.add_argument("--mode", default="smoke", choices=["smoke","production"])
    args = p.parse_args()

    print("=== 二创工 Agent 12 步流水线 ===")
    print("video:", args.video)
    print("direction:", args.direction)
    print("voice:", args.voice)
    print("mode:", args.mode)
    print()

    if not os.environ.get("MINIMAX_API_KEY"):
        print("ERROR: MINIMAX_API_KEY not in env", file=sys.stderr)
        sys.exit(1)

    # 12 步简明说明
    STEPS = [
        "1. 接收任务 (input 校验)",
        "2. ASR 转录 (whisper)",
        "3. 拉片报告 (ffprobe + 视觉)",
        "4. 反向提案 (N 张方向卡)",
        "5. 调度并行 (资源分配)",
        "6. 原创脚本 (MiniMax-Text-01 按提示词改写)",
        "7. 4 红线自检 (无 AI 腔/不堆叠...)",
        "8. AI 配音 (scripts/infer_with_voice.py --voice=...)",
        "9. 素材生成 (本地占位/未来 API)",
        "10. 剪辑合成 (PIL 帧 + ffmpeg)",
        "11. 必达校验 (6 项 + 4 刻度)",
        "12. 归档 + 日志 + manifest",
    ]
    for s in STEPS:
        print(" -", s)

    print()
    print("当前可用工具链 (min viable pipeline):")
    print(" [Step 6] python scripts/gen_3_themes.py")
    print(" [Step 8] python scripts/infer_with_voice.py --voice=ID --text=... --output=...")
    print(" [Step 10] tmp/zuibishixiuli_smoke/step10_v8_finalize.py (合成)")
    print()
    print("声音库 (Sheet_voice/):")
    for v in os.listdir(os.path.join(PROJ_DIR, "Sheet_voice")):
        print(" -", v)

if __name__ == "__main__":
    main()
