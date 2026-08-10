# AI 视频生成 Agent · 二创工

> 基于岗位卡《01-岗位卡.md》+ 3 个视频生成 Skill 整合的 **全 AI 自动化视频二创工作流**。
> 输入一条对标视频(链接 / MP4) + 选给配置,Agent 自动跑通 12 步流水线产出可直接发布的 MP4。

---

## 一、当前状态

| 维度 | 值 |
|---|---|
| **版本** | v3 · 2026-08-09 · 全 AI 自动化 |
| **岗位卡** | `01-岗位卡.md`(已签 OK) |
| **工作流** | `02-工作流程.md`(v3 · 已落地) |
| **Skill 已装数** | **51 / 51**(100%) |
| **IndexTTS2** | ✅ Python 包 + 仓库已装 |
| **LLM/TTS/生图** | ⏸ 待回填 MiniMax base URL + API Key |

---

## 二、文件结构

```
AI视频生成Agent/
├── 01-岗位卡.md                   ← 岗位定义(权威)
├── 02-工作流程.md                 ← 12 步工作流(v3)
├── README.md                      ← 本文档
├── package.json                   ← Node 依赖
├── package-lock.json
├── node_modules/                  ← remotion + hyperframes
├── IndexTTS2/                     ← 本地 TTS 仓库+已 pip install -e .
└── .agents/skills/                ← 51 个 Skill 安装位置
    ├── video-shotcraft/           ← 镜头卡 + Ink Press 模板 + SFX
    ├── rnskill/                   ← umbrella 仓(marketplace)
    ├── ra-逐字稿提取skill/
    ├── ra-video-wash-pipeline/
    ├── ra-人话/
    ├── ra-video-production-director/
    ├── tts-skill/
    ├── dbs-ai-check / dbs-hook / dbs-resonate / ...(约 25 个 dbs-* 业务诊断)
    ├── rn-cover-skill / rn-motion-director / rn-replica-qc / ...(动效)
    ├── skill-captions / skill-cover / video-use / ...(辅助)
    ├── heygen-digital-avatar / ian-xiaohei-illustrations / xhs-article-to-images
    └── ...(共 51 个)
```

---

## 三、依赖栈

### 3.1 Python 包

| 包 | 版本 | 用途 |
|---|---|---|
| openai (SDK) | 最新 | MiniMax API 客户端(OpenAI 兼容) |
| openai-whisper | 20250625 | 音视频转写(Step 3 对标拉片) |
| edge-tts | 7.2.8 | TTS 兜底 |
| ffmpeg-python | 0.2.0 | Python FFmpeg 绑定 |
| loguru | 0.7.3 | 日志 |
| pyJianYingDraft | 0.3.0 | 剪映草稿导出(可选,岗位卡目前不做) |
| **yt-dlp** | **2026.02.21**(从 2023.12.30 升级) | 视频下载/解析 |
| **IndexTTS2** | 0.1.1 | 本地声音克隆 TTS(包+仓库) |
| torch / transformers / torchaudio / numba | (IndexTTS2 依赖) | IndexTTS2 运行时 |

> **版本警告**:IndexTTS2 期望 `transformers==4.36.2 / tokenizers==0.15.0`,当前装的是 4.53.2 / 0.21.0(由 requirements.txt 决定)。当前仅 WARN 级,实际跑时若遇到 fine-grained API 不兼容再针对性降级。

### 3.2 Node 包

| 包 | 版本 | 用途 |
|---|---|---|
| remotion | 4.0.507 | React 视频框架(Step 10 剪辑合成) |
| @remotion/cli / renderer / bundler | * | Remotion 子包 |
| hyperframes | 0.7.103 | 文字动效(Step 10) |
| @hyperframes/player / core | * | HyperFrames 子包 |

### 3.3 Skill(项目级 `.agents/skills/`)

- **video-shotcraft**(1):Remotion 镜头配方卡(104 张)+ 样式(162)+ 动态样片(161)+ **Ink Press 兜底模板** + BGM(5 首)+ SFX(149 条)
- **rnskill**(50):ra-* 内容创作、tts-skill 配音、dbs-* 业务诊断、rn-* 动效 等

详见 `02-工作流程.md` 第一节。

---

## 四、运行方法

### 4.1 准备工作(用户一次配置)

1. **配置 MiniMax API Key**(待你回填 base URL 后):
   ```powershell
   # 推荐:写到 env,不进项目
   [Environment]::SetEnvironmentVariable("MINIMAX_API_KEY", "sk-xxx", "User")
   [Environment]::SetEnvironmentVariable("MINIMAX_BASE_URL", "https://api.MiniMax.chat/v1", "User")
   ```
   ⚠️ **不要把 Key 直接写在文档里** — 用环境变量或在 Codex 对话中设,验证完即清。

2. **准备一条测试用的对标视频**(MP4 最方便,或者一条公开的抖音 / B站 / YouTube 链接)

3. **首次冒烟测试**:素材库为空 → Agent 会自动从对标拉片 + 联网搜图自愈(耗时 +5-10 分钟,只发生一次)

### 4.2 启动模式

| 模式 | 命令 | 产出 |
|---|---|---|
| **冒烟** | (默认) | 1 张 MP4,`桌面\二创出片\项目名_日期_01.mp4` |
| **生产** | `python agent/pipeline.py --mode=production` | 3 张 MP4,`_01` / `_02` / `_03` 后缀 |

### 4.3 端到端时长预估

| 模式 | 单条 | 批量(3 张) |
|---|---|---|
| 首次冒烟(库空) | **30-50 分钟** | — |
| 二次冒烟(库已建) | **15-25 分钟** | — |
| 生产(3 张 6-11 步并行) | — | **25-45 分钟** |

真人参与时间:约 **0 分钟**(端点介入;真正的卡位是 Step 6/7/9 的 AI 自检,不再有"人试听/人校对")

---

## 五、Github 镜像代理(避免限速)

由于网络出口限制(直连 GitHub 21 KB/s 且长连接被掐),本项目仓库统一走 **gh-proxy.com** 镜像:

```
https://gh-proxy.com/https://github.com/{owner}/{repo}/archive/refs/heads/main.zip
```

实测:21 MB IndexTTS2 zip 3.4 秒下完 / 45 MB video-shotcraft 4.4 秒 / 65 MB rnskill 7.3 秒。**速率约 8-10 MB/s**。

后续有需要拉新仓库时,沿用此模板。

---

## 六、版本演进

| 版本 | 日期 | 关键变化 |
|---|---|---|
| v0 | 早于本仓库 | 纯聊天式手动推 |
| v1(岗位卡) | 早 | 输入/输出/8 步动作/标准/兜底/边界 6 大块锁定 |
| v2(v0 工作流) | 早 | 12 步人工流程草案 |
| v3(全 AI 自动化) | 2026-08-09 | 51 个 Skill 集成 + 反向提案(不等人挑)+ AI 自检替代人听/校对 + IndexTTS2 + 镜像代理绕开 GitHub 限速 |

---

## 七、维护备忘

- **改岗位卡**:`01-岗位卡.md` 是设定之源;改完同步更新 `02-工作流程.md` 引用
- **加 Skill**:`npx skills add <repo> --agent codex` 或下载 zip 拷到 `.agents/skills/`
- **换 TTS**:MiniMax TTS(在线)/ IndexTTS2(本地)/ edge-tts(免费兜底)/ tts-skill 任选
- **复用素材库**:首次跑空 → 自动入库;后续跑 → 命中引用计数; **高引用素材优先复用**(Step 12 写回机制)

---

## 八、待用户回填(运行前必须)

| 项 | 说明 |
|---|---|
| **MiniMax base URL** | 控制台"模型广场" / API 文档里的 endpoint |
| **MiniMax API Key** | env 变量写 `MINIMAX_API_KEY`,长度 23 / 125 字符,前缀 `sk-cp-` 或其他 |
| **冒烟测试视频** | MP4 文件,或一条公开的对标链接 |
## 📦 GitHub 备份 (回退用)

本项目已初始化 git 仓库,可直接 push 到 GitHub:
`ash
git init
git add .
git commit -m 'Initial commit'
git remote add origin https://github.com/<user>/<repo>.git
git push -u origin main
``n
