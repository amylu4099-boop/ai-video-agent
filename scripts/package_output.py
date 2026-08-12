# -*- coding: utf-8 -*-
"""package_output.py: 标准化打包 v5 产物到桌面出片目录

用法:
  python scripts/package_output.py <project> <title> [options]

示例:
  python scripts/package_output.py qindaimiewang 秦朝灭亡有多惨
  python scripts/package_output.py wunv 中国历史上最传奇的五个女人 --date 2026-08-12

自动完成:
  1. 创建 <date>_<title> 文件夹
  2. 复制 mp4 (v5_YYYY-MM-DD_01.mp4)
  3. 复制 script.json (从 script_v5b.json)
  4. 复制 audio.mp3 (从 audio_v5b.mp3)
  5. 生成 script.txt (可读纯文本)
  6. 生成 README.md (项目信息)

输出位置: 桌面/二创出片/<date>_<title>/
"""
import argparse
import os
import json
import shutil
import datetime


def main():
    parser = argparse.ArgumentParser(
        description='打包 v5 项目到桌面出片目录 (日期_标题/)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='示例见 docstring'
    )
    parser.add_argument('project', help='项目名 (拼音, 如 qindaimiewang)')
    parser.add_argument('title', help='视频标题 (中文, 用于文件夹名)')
    parser.add_argument('--work', default=None, help='工作目录 (默认 tmp/<project>_smoke)')
    parser.add_argument('--date', default=None, help='日期 YYYY-MM-DD (默认今天)')
    parser.add_argument('--desk', default='C:\\Users\\Michael\\Desktop\\二创出片',
                        help='桌面出片根目录')
    parser.add_argument('--mp4', default=None, help='mp4 文件名 (默认 <project>_v5_<date>_01.mp4)')
    parser.add_argument('--audio', default='audio_v5b.mp3', help='audio 源文件名')
    parser.add_argument('--script', default='script_v5b.json', help='script 源文件名')
    parser.add_argument('--branch', default='codex/v5-guoshengtong', help='Git 分支')
    args = parser.parse_args()

    today = args.date or datetime.date.today().strftime('%Y-%m-%d')
    repo_root = 'C:\\Users\\Michael\\Desktop\\AI视频生成agent\\AI视频生成Agent'
    work_dir = args.work or os.path.join(repo_root, 'tmp', f'{args.project}_smoke')
    mp4_name = args.mp4 or f'{args.project}_v5_{today}_01.mp4'

    out_dir = os.path.join(args.desk, f'{today}_{args.title}')

    src_mp4 = os.path.join(args.desk, mp4_name)
    src_script = os.path.join(work_dir, args.script)
    src_audio = os.path.join(work_dir, args.audio)

    missing = []
    if not os.path.exists(src_mp4):
        alt = os.path.join(work_dir, mp4_name)
        if os.path.exists(alt):
            src_mp4 = alt
        else:
            missing.append('  mp4: ' + src_mp4 + ' (或 ' + alt + ')')
    if not os.path.exists(src_script):
        missing.append('  script: ' + src_script)
    if not os.path.exists(src_audio):
        missing.append('  audio: ' + src_audio)

    if missing:
        print('缺少源文件:')
        for m in missing:
            print(m)
        return 1

    if os.path.exists(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir)

    shutil.copy(src_mp4, os.path.join(out_dir, mp4_name))
    shutil.copy(src_script, os.path.join(out_dir, 'script.json'))
    shutil.copy(src_audio, os.path.join(out_dir, 'audio.mp3'))

    with open(os.path.join(out_dir, 'script.json'), encoding='utf-8') as f:
        data = json.load(f)
    parts = list(data['hook'])
    for s in data['segments']:
        parts.append(s['text'])
    parts.extend(data['ending'])
    with open(os.path.join(out_dir, 'script.txt'), 'w', encoding='utf-8') as f:
        f.write('\n\n'.join(parts))

    n_hook = len(data['hook'])
    n_seg = len(data['segments'])
    n_end = len(data['ending'])
    n_total = n_hook + n_seg + n_end
    total_chars = sum(len(s) for s in data['hook']) + sum(len(s['text']) for s in data['segments']) + sum(len(s) for s in data['ending'])

    readme = f'''# {today}_{args.title}

## 目录内容

| 文件 | 说明 |
|------|------|
| `{mp4_name}` | 成品视频 (1080x1920, 30fps, h264/aac) |
| `script.json` | 文案结构 (hook + segments + ending) |
| `script.txt` | 纯文本文案 (直接可读) |
| `audio.mp3` | 配音 (edge-tts 云扬 rate=-5%) |
| `README.md` | 本文件 |

## 项目信息

- **日期**: {today}
- **项目**: `{args.project}`
- **主题**: {args.title}
- **总字数**: {total_chars} 字
- **段数**: hook {n_hook} + segments {n_seg} + ending {n_end} = {n_total}
- **声纹**: zh-CN-YunyangNeural (edge-tts, rate=-5%)
- **Git 分支**: {args.branch}

## 工作流 (v5 规范)

1. **Step 1-3**: 接收任务 + 资源就绪 + ASR 拉片
2. **Step 4**: 反向提案 (主轴=慰藉, 历史事实)
3. **Step 5-6**: 全本脚本生成 (MiniMax-Text-01, max_tokens=16000)
4. **Step 7**: 4 红线自检
5. **Step 8**: edge-tts 配音 (rate=-5%)
6. **Step 9**: MiniMax image-01 生图 (1024x1820)
7. **Step 10**: PIL resize 1080x1920 + ffmpeg 帧合成
8. **Step 11-12**: 总评 + 归档 + git commit

## 关联脚本

- `scripts/{args.project}_v5b.py` - LLM 全本生成
- `scripts/{args.project}_v5c.py` - MiniMax image-01 + ffmpeg 合成
- `tmp/{args.project}_smoke/` - 临时工作目录

## 重新生成

```bash
# 重新跑 v5b (LLM 全本)
python scripts/{args.project}_v5b.py

# 重新跑 v5c (AI 图 + 合成)
python scripts/{args.project}_v5c.py

# 重新打包到桌面
python scripts/package_output.py {args.project} {args.title}
```
'''
    with open(os.path.join(out_dir, 'README.md'), 'w', encoding='utf-8') as f:
        f.write(readme)

    print('打包完成: ' + today + '_' + args.title)
    print('   ' + out_dir)
    for f in sorted(os.listdir(out_dir)):
        size = os.path.getsize(os.path.join(out_dir, f))
        print('   ' + f + ': ' + '{:,}'.format(size) + ' bytes')
    return 0


if __name__ == '__main__':
    exit(main())