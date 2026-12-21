# 后端 A：内置浏览器全自动操控 Google Flow 实操 SOP

当用户没有付费 Gemini API Key，但已在 Chrome 里登录了 **Google Flow**（`https://labs.google/fx/tools/flow` 或 `https://flow.google.com`）订阅账号时，使用内置浏览器子代理按以下 SOP 全流程自动化出图、出片并下载。

---

## 0. 前置检查与登录门禁
1. 用浏览器打开 `https://labs.google/fx/tools/flow`（登录后会自动跳至 `https://flow.google.com`）。
2. 若遇到 Google 登录页或验证码：**立刻暂停并向用户汇报**，等用户在浏览器窗口手动完成登录，再用 `send_message` 恢复同一浏览器子代理（绝不另起新标签重来，绝不尝试绕过登录或验证码）。
3. 点击 **`+ 新建项目`（New project）**，记下当前项目 URL（如 `https://flow.google.com/project/<uuid>`）——**整条片的 5 张母图、3 张宫格和 4 段视频全部留在同一个项目里**，方便直接从画廊互挂参考图，无需来回上传！

---

## 1. 核对模型面板参数（已实测验证的 Flow UI 配置）
- **生图模式（`图像`）**：
  - 模型：`Nano Banana 2.1`（思考模式选 `High`）
  - 批次数量：务必调成 **`x1`**（省点数！）
  - 比例：资产母图 `CHAR / PROP / PET` 选 **`16:9`**；空景 `SCENE_01 / SCENE_02` 和全部四宫格 `GRID_*` 选 **`9:16`**
  - 下载规格：第一层母图下 1K 原图即可；**第二层四宫格务必点 `4K 已高清重塑` 后下载**，方便 Agent 高清验机械细节！
- **生视频模式（`视频` → `素材` / Ingredients）**：
  - 模型：**`Omni 1.2 Flash`**（原生支持 **3–15 秒** + 最多 **6 张参考图** + 原生同步 ASMR 音效）
  - 比例：**`9:16`**
  - 基础分辨率：打样用 **`720p`**（8 秒约 24 积分，15 秒约 60 积分），验片过关后再点 **`1080p 已高清重塑`**（仅 5 积分）并下载 MP4！
  - 时长滑块：**强烈推荐设为 `8 秒`**（每段只干 1–2 个动作，稳定零变形）。

---

## 2. 浏览器四阶段严格推进流程

### 阶段一：生成 5 张第一层资产母图
1. 依次提交 `CHAR_01`（16:9）、`PROP_01`（16:9）、`PET_01`（16:9）、`SCENE_01`（9:16）、`SCENE_02`（9:16）。
2. 全部下载后，主 Agent 用 `read_file` 逐张核验：无文字、无水印、无假 CG 光泽、核心道具几何结构清晰。
3. 归档到项目 `assets/` 目录。

### 阶段二：生成 3 张 4K 四宫格分镜（严防“脏参考污染”！）
1. 每次点输入框旁的 `+` 号从项目画廊选参考图时，**只选第一层干净资产母图**（例如 `GRID_A` 只挂 `CHAR_01 + PROP_01 + SCENE_01`；`GRID_C` 挂 `CHAR_01 + PROP_01 + PET_01 + SCENE_01 + SCENE_02`）。
2. 严禁把之前生成的旧废宫格留在参考栏里！
3. 生成完后 4K 下载，**先停下来不生视频**，主 Agent 用 `read_file` 逐格执行 [`pitfalls_and_fixes.md`](pitfalls_and_fixes.md) 中的 **5 项机械安检门**（工具穿透方向、开孔位置、主体正放、起点为空、内部伸手装配）。有任何一处物理错误，只重跑那一张宫格，直到全过关！

### 阶段三：提交 4 段 8 秒 Omni 1.2 Flash 视频
1. 切到 `视频` → **`素材`（Ingredients）** → `Omni 1.2 Flash` → `9:16` → `720p` → `8 秒` → `x1`。
2. 每段只挂本段所需的 **3–4 张干净资产 + 对应的那 1 张最新已过关宫格**（不要点错画廊里的旧版废宫格！）：
   - `CLIP_01`：`CHAR_01 + PROP_01 + SCENE_01 + GRID_A`
   - `CLIP_02`：`CHAR_01 + PROP_01 + SCENE_01 + GRID_B`
   - `CLIP_03`（衔接桥）：`CHAR_01 + PROP_01 + GRID_B + GRID_C`
   - `CLIP_04`（暖光验收）：`CHAR_01 + PET_01 + SCENE_02 + GRID_C`
3. 提示词顶部必须自带全屏防四分屏锁（`NEVER split-screen, NEVER 2x2 grid`）。
4. 每段生成完后，先在 Flow 播放器里快速拖动核对无四分屏、无大穿帮 → 点击 **`1080p 已高清重塑`** → 下载 MP4 到 `clips/` 目录。

### 阶段四：本地精确剪辑、ASMR 响度母带与全片 QA
1. 如某段 8 秒中局部 1–2 秒有轻微失手（例如叉子前 1.9 秒碰到了凳腿），先跑：
   ```bash
   python scripts/assemble_silent_diy.py --detect-cuts clips/CLIP_01.mp4
   ```
   拿到精确切镜时间点写入 `manifest.json` 的 `assembly.cuts`（用 `ranges` 挖掉瑕疵段）。
2. 一键拼接、ASMR 软削峰提亮至 `-14.5 LUFS`、出 1fps 全片验片表与封面图：
   ```bash
   python scripts/assemble_silent_diy.py project_manifest.json -o output/final_1080p.mp4
   ```
3. 主 Agent 用 `read_file` 检查 `final_1080p_qa_1fps.jpg` 与音频响度（`-14 ± 1.5 LUFS`），确认零瑕疵后交付成片！
