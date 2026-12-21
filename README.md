# Silent DIY Studio · 写实 AI 无声手工改造 Skill

[中文](#中文) · [English](#english)

本仓库是一个可直接交付生产的 **Claude / Codex / Antigravity Skill**，完整复刻 IG 百万粉、月播破亿的 **Silent Builder** 写实旧物改造短视频工作流——**不用实拍、不用配音、零 BGM**，从一句话选题自动产出 1080×1920 以假乱真的纯 ASMR 手工改造短片。

<a href="https://raw.githubusercontent.com/10291124jcjc-dotcom/silent-diy-studio/main/assets/demo.mp4"><img src="assets/preview.gif" width="360" alt="Silent DIY Studio 实测样片演示（点击查看 28 秒 1080p 有声完整版）"></a>

28 秒实测全工序样片（[`assets/demo.mp4`](assets/demo.mp4)，点击上方动图或链接看有声完整版）：同一位灰帽大叔在明亮厨房里用烧红餐叉烫穿红塑料凳横梁（冒白烟 + 滋啦声）→ 穿麻绳编织十字猫床 → 黑钉枪伸进凳内拱门固定深棕布帘（4 声咔哒）→ 拉开系对称蝴蝶结并塞进鹅黄毛绒猫垫 → 拎进暖阳光木地板放下退场 → 大橘猫走近“喵～”一声钻进窝揣手看镜头打呼噜收尾。全片实测响度 **`-14.7 LUFS`**。

---

## 中文

### 为什么不是普通提示词合集，而是能直接交付的工程化 Skill

- **原生支持双后端（二选一，按需切换）**：
  - **浏览器操控 Google Flow**：无需付费 API Key，Agent 用内置浏览器直接操作已登录的 Google Flow，同一项目里串行跑 `Nano Banana 2.1`（4K 出图）+ `Omni 1.2 Flash`（8 秒多参考图音画同出），详见 [`references/flow_browser_sop.md`](references/flow_browser_sop.md)。
  - **直连 Gemini Omni 1.2 Flash API**：配好 `GEMINI_API_KEY` 后，运行 [`scripts/omni_api_runner.py`](scripts/omni_api_runner.py) 走 `google-genai` `v1beta` Interactions API + Files API 命令行一键批跑、断点续传、单镜重跑，详见 [`references/api_omni_guide.md`](references/api_omni_guide.md)。
- **三层资产锁定架构，日更 100 条不换脸**：
  - **第一层（5 张母图永久复用）**：人物三视图 + 道具工具图 + 宠物图 + 施工厨房空景 + 暖光验收空景——换新选题只需换道具图；
  - **第二层（3 张 4K 四宫格分镜 + 5 项机械安检门）**：先验力学逻辑再花视频积分；
  - **第三层（4 段 × 8 秒 Omni 视频 + 本地精准剪辑母带）**：自动挖掉 1–2 秒局部微瑕，并把 Omni 原生 `-41 dB` 偏轻的环境音软削峰精调至 **`-14.5 LUFS`** 手机外放广播级响度。
- **把实测踩过的 8 个硬核大坑全写进了防呆规则**：包括 15 秒贪心塞镜变形、餐叉高俯角烫到上边缘、编网凳子倒扣与提前画满、钉枪压在凳顶打空枪、跳过绑帘导致猫垫凭空瞬移、旧废宫格脏参考污染、四宫格触发四分屏视频、Omni 音轨过轻与中文路径报错——全部记录在 [`references/pitfalls_and_fixes.md`](references/pitfalls_and_fixes.md)。
- **内置新剧本指南 + 5 套高潜力爆款选题蓝图**：塑料桶保暖猫窝、旧轮胎粗麻绳暖光茶几、矿泉水瓶水泥花园桌、洗衣篮双层猫别墅、木托盘阳台卡座，见 [`references/script_and_storyboard_guide.md`](references/script_and_storyboard_guide.md) 与 [`templates/topic_blueprints.json`](templates/topic_blueprints.json)。

### 安装

把仓库链接发给 Claude Code / Codex / Antigravity，说「帮我装成 Skill」。

本地剪辑与母带依赖：
```bash
pip install numpy scipy opencv-python
# 若使用 API 后端（scripts/omni_api_runner.py），额外安装：
pip install google-genai pillow
```
同时确保系统已安装 `ffmpeg` 与 `ffprobe`。

### 快速使用

**方式 1：内置浏览器模式（Google Flow）**
装好 Skill 后直接对 Agent 说：
> 用 silent-diy-studio，走 Google Flow 浏览器模式，给我做一条“蓝色大塑料桶改温暖户外猫窝”的写实无声手工视频。

**方式 2：Omni API 命令行模式**
```bash
export GEMINI_API_KEY="AIza..."

# 0. 空跑检查清单与参考图依赖（0 费用）
python scripts/omni_api_runner.py templates/project_manifest.example.json --work-dir work/cat_stool --dry-run

# 1. 出第一层 5 张资产母图
python scripts/omni_api_runner.py templates/project_manifest.example.json --work-dir work/cat_stool --stage assets

# 2. 出第二层 3 张 4K 四宫格分镜（先验物理逻辑，有问题用 --only GRID_A --force 单修）
python scripts/omni_api_runner.py templates/project_manifest.example.json --work-dir work/cat_stool --stage grids

# 3. 出第三层 4 段 8s Omni 1.2 Flash 原生 ASMR 视频
python scripts/omni_api_runner.py templates/project_manifest.example.json --work-dir work/cat_stool --stage videos --resolution 1080p

# 4. 精准切镜 + ASMR 响度精调至 -14.5 LUFS + 自动出全片 1fps 验片接触表与封面
python scripts/assemble_silent_diy.py templates/project_manifest.example.json --work-dir work/cat_stool -o work/cat_stool/final_1080p.mp4
```

详细操作规范见 [`SKILL.md`](SKILL.md)。

### 许可

MIT License。玩法形态灵感参考海外写实 AI 手工账号（如 Silent Builder），全部代码、提示词工程、文档与实测演示样片均从零原创制作，不含任何第三方素材。

---

## English

A production-ready **Claude / Codex / Antigravity Skill** for creating hyper-realistic, voice-free, pure-ASMR AI DIY upcycling shorts (inspired by *Silent Builder*'s 100M+/month format).

- **Dual Execution Backends**:
  1. **Built-in Browser Automation for Google Flow** (`references/flow_browser_sop.md`): Runs Nano Banana 2.1 (4K) + Omni 1.2 Flash (8s multi-reference native ASMR) inside your logged-in Flow workspace with zero API key needed.
  2. **Direct Gemini Omni 1.2 Flash API** (`scripts/omni_api_runner.py` + `references/api_omni_guide.md`): Automated resumable batch runner using `google-genai` `v1beta` Interactions API + Files API.
- **3-Layer Zero-Drift Architecture**: Reusable 5-asset bible (`CHAR_01`, `PROP_01`, `PET_01`, `SCENE_01`, `SCENE_02`) → mechanically audited 4K 2×2 storyboard grids → 4 focused 8-second Omni clips → precision FFmpeg assembly & `-14.5 LUFS` ASMR mastering (`scripts/assemble_silent_diy.py`).
- **8 Real Production Pitfalls Documented & Solved** (`references/pitfalls_and_fixes.md`), plus 5 ready-to-shoot viral upcycling blueprints (`templates/topic_blueprints.json`).

Demo: [`assets/demo.mp4`](assets/demo.mp4) (`27.88s`, `1080×1920`, `-14.7 LUFS` native ASMR audio). License: MIT.
