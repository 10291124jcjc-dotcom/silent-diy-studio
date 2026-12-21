---
name: silent-diy-studio
description: 写实 AI 无声手工 / 旧物改造短视频全流程制作 Skill（对标 IG 百万粉、月播 1 亿的 Silent Builder 打法）：从一句话选题出发，按「三层工业化流水线」产出以假乱真的 9:16 竖屏 1080p 无台词纯 ASMR 改造短片（5 张固定资产母图锁死人设/道具/双场景 → 3 张 4K 四宫格分镜强制机械物理安检 → 4 段 8 秒 Omni 1.2 Flash 音画同出视频 → 本地 FFmpeg 精准剪辑与 -14.5 LUFS ASMR 响度精调）。原生支持「双后端」：1）内置浏览器全自动操控 Google Flow（零 API 费、直调 Nano Banana 2.1 + Omni 1.2 Flash）；2）直连 Gemini Omni 1.2 Flash API（scripts/omni_api_runner.py 批量断点续传）。内置 8 条实测血泪避坑铁律、5 套现成爆款选题蓝图与本地剪辑母带工具。用户说「做一条 Silent Builder 同款视频」「写实 AI 旧物改造」「无声手工 DIY 视频」「AI 塑料凳改猫窝」「做一条逼真的手工短视频」「用 Flow / Omni 做手工视频」时使用，哪怕没提 Skill 名字。End-to-end photorealistic Silent DIY / upcycling short-form video studio (5-asset bible + mechanically audited 4K 2x2 storyboards + Omni 1.2 Flash dual-backend via Google Flow browser automation or Gemini API + FFmpeg ASMR loudness mastering).
---

# Silent DIY Studio · 写实 AI 无声手工改造全流程 Skill

本 Skill 完整沉淀了 1:1 实测复刻 IG 1,831 万播放《红塑料凳改猫窝》的真实工业化生产链路（从 v1 翻车迭代到 v3 27.88 秒全工序零穿帮、`-14.7 LUFS` 原生 ASMR 成片），用于批量生产 **Silent Builder** 风格的高写实、无台词、纯物理环境音旧物改造短视频。

---

## 0. 开工前先确认 3 件事

1. **用中文与用户沟通**。
2. **先定后端（二选一，用户没说直接问）**：
   - **后端 A（内置浏览器操控 Google Flow，推荐无 API Key 用户）**：直接在已登录的 Chrome 里打开 Google Flow（`https://labs.google/fx/tools/flow`），用 Flow 内置 `Nano Banana 2.1` + `Omni 1.2 Flash` 在同一项目内完成生图与生视频，详见 [`references/flow_browser_sop.md`](references/flow_browser_sop.md)。
   - **后端 B（直连 Gemini Omni 1.2 Flash API，适合批量自动化）**：配置 `GEMINI_API_KEY` 后用 `scripts/omni_api_runner.py` 走 `google-genai` `v1beta` Interactions API + Files API 全自动跑完，详见 [`references/api_omni_guide.md`](references/api_omni_guide.md)。
3. **先定选题与人设**：
   - 问用户要做什么旧物改造（不知道做什么就从 [`templates/topic_blueprints.json`](templates/topic_blueprints.json) 里挑 3 个推荐）。
   - **日更复用机制**：如果是系列号，先检查工作目录 `assets/` 下是否已有现成的 `CHAR_01`（固定主角三视图）、`SCENE_01`（工坊/厨房空景）、`SCENE_02`（暖光验收房空景）；**已有直接复用，新的一集只换 `PROP_01`（新道具与工具）和 `PET_01`（可选宠物）！**

> 必备本地依赖（本地剪辑、切图、响度母带与验片用）：Python 3.10+、`pip install numpy scipy opencv-python`（若走 API 后端再加 `google-genai pillow`），以及命令行可用的 `ffmpeg` / `ffprobe`。

---

## 1. 怎么写一个能爆的新剧本（必读核心法则）

完整写作规范与反 CGI 写实词库见 [`references/script_and_storyboard_guide.md`](references/script_and_storyboard_guide.md)，执行时死守以下 4 条底线：

1. **选题四件套**：`5 块钱国民废品`（红塑料凳 / 塑料桶 / 旧轮胎 / 矿泉水瓶）+ `反常识日常土法工具`（烧红餐叉烫孔 / 热美工刀 / 手动钉枪 / 粗麻绳）+ `高反差精致成品` + `结尾活体或功能验收`（橘猫/柯基钻进打呼噜 / 暖光点亮）。
2. **严禁单段 15 秒硬塞 5 个工序**：实测虽然 Omni 1.2 Flash 支持最长 15 秒，但塞进 5 个手部复杂工序必然导致主体变形和假动作。**标准成片严格拆成 4 段 × 8 秒（每段最多 2 个紧密动作）**：
   - **CLIP_01（8s）**：亮原物（1.4s）→ 斜 45° 大特写土法核心加工冒烟/切口（6.5s）
   - **CLIP_02（8s）**：正放主体从空到满真实成型（4.5s）→ 手与工具伸入内部腔体装配（3.5s）
   - **CLIP_03（8s，衔接过渡桥）**：拉开绑门帘 / 放进软垫 / 细节收口（**绝不允许跳步导致下一镜配件凭空瞬移！**）
   - **CLIP_04（8s）**：切暖光实景摆位并转身退场（2.5s）→ 固定机位宠物走入发声、进窝趴下打呼噜验收（5.5s）
3. **彻底去“AI 塑料感”**：全套图和视频提示词一律用 `raw candid iPhone 15 Pro photograph / video`、`natural ungraded window daylight`、`subtle surface micro-scratches`、`natural skin texture and arm hair`，**禁用 `cinematic / 8k / Unreal Engine / studio lighting`**。
4. **零 BGM、零台词、纯原生 ASMR**：每条视频提示词显式写死 `NO background music, NO talking, NO voiceover, pure raw real-world ASMR crafting sounds only`，并在每个时间戳后写清物理发声词（塑料落木桌闷响、热金属滋啦烫塑料声、麻绳摩擦孔洞声、4 声清脆手动钉枪咔哒声、布料拍垫声、木地板脚步声、清晰猫叫与低沉呼噜声）。

---

## 2. 三层工业化执行 SOP（含 2 道硬性人工/Agent 质量门禁）

开工时先在项目目录生成一份 `project_manifest.json`（可直接复制 [`templates/project_manifest.example.json`](templates/project_manifest.example.json) 改写成新选题）。

### 第一层：生成 5 张固定资产母图（`assets/`）
- `CHAR_01`（16:9，主角正/侧/背三视图，纯浅灰底）
- `PROP_01`（16:9，核心改造物体三视图 + 右侧平铺全部土法工具与软装配件）
- `PET_01`（16:9，验收宠物行走侧姿 + 进窝揣手看镜头正姿，纯家居题可省）
- `SCENE_01`（9:16，明亮施工厨房/工坊空景，无人无道具）
- `SCENE_02`（9:16，暖光验收实景空景，白木墙 + 浅色木地板 + 右上斜射金色窗光）
- **门禁 1**：用 `read_file` 逐张验图，确认无文字、无水印、无假 CG 质感、主角和道具几何清晰，再进入第二层。

### 第二层：生成 3 张 4K 四宫格分镜图（`grids/`）
- **参考图隔离铁律**：生成任何一张四宫格时，**只挂第一层干净母图**，严禁把之前生成的旧废分镜图留在参考池里（否则“脏参考污染”会把错误构图传染给下一版）。
- 生成 `GRID_A`（对应 CLIP_01）、`GRID_B`（对应 CLIP_02）、`GRID_C`（对应 CLIP_03 + CLIP_04），全部 4K 高清保存。
- **门禁 2（机械逻辑 5 项硬安检 — 不通过绝不生视频！）**：
  用 `read_file` 放大检查 3 张四宫格，逐项核对 [`references/pitfalls_and_fixes.md`](references/pitfalls_and_fixes.md)：
  1. 工具施力方向是否为真实 3D 穿透（例如烫孔餐叉必须斜 45° 从前景左下垂直刺入横梁**竖直侧面正中**，绝不能烫在窄上沿、绝不能平贴壁面、绝不能扎凳腿）？
  2. 编织/缠绕类道具是否 100% **正放直立、顶部结构完整**，且起点格为空腔刚穿头 2 根（绝不倒扣、绝不一上来编满）？
  3. 内部装配工具（钉枪/热熔胶）是否明确**手伸进物体腔体内部顶沿**操作（绝不压在外顶面打空枪）？
  4. 软装成品（布帘/垫子）是否严丝合缝位于结构**内侧**，与 `GRID_C` 暖光房形态 100% 同一物件？
  5. 两镜之间是否存在配件凭空出现？若有，必须有 `CLIP_03` 过渡桥补齐动作！
  > 发现任何 1 处物理穿帮，只重修对应那一张宫格（必要时向用户展示确认），**全对后再花视频积分**！

### 第三层：生成 4 段 8 秒 Omni 1.2 Flash 视频（`clips/`）
- **强制全屏锁**：每条视频提示词顶部必须带 `IMPORTANT FORMAT RULE: Render as ONE continuous FULL-SCREEN 9:16 vertical single-camera video edge-to-edge (NEVER split-screen, NEVER 2x2 grid, NEVER black divider lines)`（`scripts/omni_api_runner.py` 已自动前置）。
- **后端 A（Google Flow 浏览器）**：按 [`references/flow_browser_sop.md`](references/flow_browser_sop.md) 在 `视频 → 素材 (Ingredients)` 中选 `Omni 1.2 Flash`、`9:16`、`720p`、`8 秒`、`x1`，每段只挂干净母图 + 对应最新已过关宫格；播完确认无四分屏和穿帮后，点 `1080p 已高清重塑` 下载。
- **后端 B（Omni API）**：执行：
  ```bash
  python scripts/omni_api_runner.py project_manifest.json --stage videos --resolution 1080p
  ```
- **视频逐段抽帧与听音 QA**：下载后对每段抽 2fps 接触表与 MP3 音轨，用 `read_file` 亲自看画面 + 听声音！若某段 8 秒中仅局部 1–2 秒有微瑕（如开头碰偏、结尾轻拉镜），**不要整段重抽**，下一步用 `--detect-cuts` 精准剪掉瑕疵帧即可！

---

## 3. 第四层：本地精准剪辑、ASMR 响度精调与交付

1. **抓精确切镜帧（按需挖掉局部 1–2 秒微瑕）**：
   ```bash
   python scripts/assemble_silent_diy.py --detect-cuts clips/CLIP_01_fork.mp4
   ```
   将精确的毫秒级切镜点写入 `project_manifest.json` 的 `assembly.cuts`（支持单段 `start`/`end` 或多段 `ranges: [[0.0, 1.458], [3.375, 7.75]]`）。
2. **一键拼接 + ASMR 母带响度提亮至 `-14.5 LUFS` + 自动出验片接触表与封面**：
   ```bash
   python scripts/assemble_silent_diy.py project_manifest.json -o output/final_1080p.mp4
   ```
   - 自动解决 Omni 原生音轨 `-41 dB` 偏轻、钉枪 `-0.5 dB` 瞬态顶峰导致普通 `loudnorm` 发闷的痛点；
   - 输出推特/IG/YouTube/抖音全平台直发兼容的 `1080×1920 H.264 High L4.1 + yuv420p + AAC-LC 48kHz + faststart`；
   - 可加 `--watermark logo.png` 在右下角自动压上防搬运品牌角标；
   - 同目录自动生成 `final_1080p_qa_1fps.jpg`（全片 1fps 接触表）和 `final_1080p_cover.jpg`。
3. **最终验收与交付**：
   - 用 `read_file` 看完 `final_1080p_qa_1fps.jpg` 确认全片 22–28 秒动作连贯、无闪帧、无穿帮，确认脚本返回的 `ebur128` 综合响度在 **`-13.5` 至 `-15.5 LUFS`** 之间；
   - 交付成片 `.mp4`、封面 `_cover.jpg` 路径，并附一句极简无标签英文短标题（如 `DIY Cat House From a Plastic Stool`，符合 Silent Builder 极简原生发法）。

---

## 4. 目录与工具速查

- [`scripts/omni_api_runner.py`](scripts/omni_api_runner.py)：Gemini Image + Omni 1.2 Flash API 批量执行器（支持 `--stage` / `--only` / `--dry-run` / `--force` / `--base-url` 断点续传）
- [`scripts/assemble_silent_diy.py`](scripts/assemble_silent_diy.py)：精确多段裁切拼接 + ASMR 软削峰母带提亮 + 切镜帧检测 + 1fps QA 接触表生成
- [`scripts/crop_grid.py`](scripts/crop_grid.py)：4K 四宫格无损裁切为 4 张 9:16 单图（Unicode 中文路径安全）
- [`references/pitfalls_and_fixes.md`](references/pitfalls_and_fixes.md)：8 条实测血泪避坑手册
- [`references/script_and_storyboard_guide.md`](references/script_and_storyboard_guide.md)：选题公式、7 步剧本模板与反 CGI 提示词词库
- [`references/flow_browser_sop.md`](references/flow_browser_sop.md)：内置浏览器自动化操控 Google Flow 完整 SOP
- [`references/api_omni_guide.md`](references/api_omni_guide.md)：直连 Gemini Omni 1.2 Flash API 接入指南
- [`templates/project_manifest.example.json`](templates/project_manifest.example.json)：1:1 实测跑通的《红塑料凳改猫窝》完整工程清单
- [`templates/topic_blueprints.json`](templates/topic_blueprints.json)：5 套可直接开拍的高潜力旧物改造新选题蓝图
