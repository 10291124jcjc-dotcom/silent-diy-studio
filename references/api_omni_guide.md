# 后端 B：直连 Gemini Omni 1.2 Flash API 自动化指南

当用户拥有付费 **Gemini API Key**（或兼容中转网关）并希望**彻底脱离浏览器、命令行一键批量跑完 5 张母图 → 3 张四宫格 → 4 段 Omni 视频 → FFmpeg 成片**时，使用本仓库自带的 [`scripts/omni_api_runner.py`](../scripts/omni_api_runner.py)。

---

## 1. 环境与依赖准备

```bash
pip install google-genai pillow numpy scipy opencv-python
```
同时确保命令行 `ffmpeg` 与 `ffprobe` 在系统 `PATH` 中可用。

配置 API Key（**注意**：`gemini-omni-1.2-flash` 需要已绑定结算的付费 Gemini API 层级，免费层会返回 `0 RPM` 限额报错）：

```bash
# macOS / Linux
export GEMINI_API_KEY="AIza..."

# Windows PowerShell
$env:GEMINI_API_KEY="AIza..."

# 可选：若使用第三方/自建兼容网关
$env:GEMINI_BASE_URL="https://your-proxy.example.com"
```

---

## 2. 技术对接细节（已核验最新 SDK 规范）

`scripts/omni_api_runner.py` 严格按照最新 `google-genai` `v1beta` 接口实现：
- **图片生成（第一层母图 + 第二层 2×2 四宫格）**：调用 `client.models.generate_content()`，支持传入最多 6 张 PIL 参考图 + `response_modalities=["IMAGE"]` + `image_config=ImageConfig(aspect_ratio=...)`。默认模型 `gemini-2.5-flash-image`（可通过 `--image-model` 或 `SILENT_DIY_IMAGE_MODEL` 切换至 `gemini-3.1-flash-image-preview` 等最新 Nano Banana 图像模型）。
- **视频生成（第三层 `gemini-omni-1.2-flash`）**：
  1. 先把所有参考图通过 **Files API (`client.files.upload`)** 上传并轮询等待状态变为 `ACTIVE`（最多支持 6 张参考图）；
  2. 自动在每条视频提示词顶部注入 **全屏单镜防四分屏锁**；
  3. 调用 **Interactions API (`client.interactions.create`)**，传 `model="gemini-omni-1.2-flash"`、`background=True`、`input=[image_uris..., text_prompt]` 及 `response_format={"type": "video", "duration": "8s", "aspect_ratio": "9:16", "resolution": "720p"|"1080p"}`；
  4. 自动后台轮询 `client.interactions.get(id=...)` 直到 `completed`，解码保存带原生同步 ASMR 音轨的 MP4！

---

## 3. 推荐分阶段执行命令（切忌跳过人工/Agent 审图门禁！）

不要一上来直接 `--stage all` 一把梭（万一某张分镜图物理逻辑错了会白烧视频费），务必按下面 4 步执行：

```bash
# 0. 先空跑核对清单与参考图依赖（0 费用）
python scripts/omni_api_runner.py templates/project_manifest.example.json --work-dir work/cat_stool --dry-run

# 1. 生成第一层：5 张固定资产母图
python scripts/omni_api_runner.py templates/project_manifest.example.json --work-dir work/cat_stool --stage assets
# 👉 检查 work/cat_stool/assets/*.jpg 全部合格

# 2. 生成第二层：3 张 2x2 四宫格分镜图
python scripts/omni_api_runner.py templates/project_manifest.example.json --work-dir work/cat_stool --stage grids
# 👉 用机械安检门逐格验图！若某张如 GRID_A 角度不对，改完提示词单跑这一张：
python scripts/omni_api_runner.py templates/project_manifest.example.json --work-dir work/cat_stool --stage grids --only GRID_A --force

# 3. 生成第三层：4 段 Omni 1.2 Flash 视频（可先 --resolution 720p 省钱打样，确认后 --resolution 1080p）
python scripts/omni_api_runner.py templates/project_manifest.example.json --work-dir work/cat_stool --stage videos --resolution 1080p

# 4. 本地精准切镜、ASMR 响度精调（-14.5 LUFS）与全片 QA 接触表生成
python scripts/assemble_silent_diy.py templates/project_manifest.example.json --work-dir work/cat_stool -o work/cat_stool/final_1080p.mp4
```

---

## 4. `project_manifest.json` 清单结构说明

参考 [`templates/project_manifest.example.json`](../templates/project_manifest.example.json)，核心四块：
- `assets[]`：`id`、`output`、`aspect_ratio`、`prompt`
- `grids[]`：`id`、`output`、`aspect_ratio`、`references`（仅填第一层母图 `id`）、`prompt`
- `videos[]`：`id`、`output`、`duration_sec`（3–15，推荐 `8`）、`aspect_ratio`、`resolution`、`references`（母图 + 对应单张最新宫格）、`prompt`
- `assembly.cuts[]`：每段视频的剪辑范围，支持 `start`/`end` 或多段 `ranges: [[0.0, 1.458], [3.375, 7.75]]`（精准挖掉中间瑕疵帧）。

### 断点续传与单镜重跑
- 脚本默认跳过已存在的输出文件（`[SKIP]`），中断后重新运行零重复计费；
- 某一段不满意时，只需改好该段 `prompt` 后加 `--only <ID> --force` 单独重跑该镜即可。
