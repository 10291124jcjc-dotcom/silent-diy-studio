# 实测踩坑与根治手册（8 条血泪避坑铁律）

以下全部来自实测 1:1 复刻 1,831 万播放《红塑料凳改猫窝》（从 v1 翻车到 v3 全工序零穿帮 27.88s 成片）过程中真实踩过的坑，每一条都已验证根治方案。**做任何新选题前，Agent 必须逐条对照自查。**

---

## 坑 1：贪心把 5 个复杂手部工序硬塞进 1 段 15 秒 Omni

- **现象**：虽然 `Omni 1.2 Flash` 原生支持最长 15 秒，但实测在 15 秒内塞入“放凳 + 烫孔 + 编网 + 钉帘 + 展示成品”5 次大硬切时，模型为赶完脚本会疯狂走捷径——编网时直接把凳子倒扣、网格第一帧就凭空画满、末尾 3 秒把红凳压扁变形。
- **根治铁律**：
  - **单段 8 秒最多只放 2 个紧密关联的物理动作**（例如：段 1 放凳+烫孔；段 2 编网+钉帘；段 3 绑门帘+放猫垫；段 4 阳光房摆位+猫验收）。
  - 总片长 22–28 秒用 **3–4 段 × 8 秒** 拼出来，比硬塞 1 段 15 秒稳定性高出一个数量级，且哪段微瑕只重跑那 1 段（24 积分），极大省钱。

---

## 坑 2：工具施力方向与机位错误（烫孔烫在窄上沿 / 叉子平贴壁面）

- **现象**：
  1. 第一次高俯角拍横梁，模型把 16 个圆孔全烫在横梁窄窄的**上边缘**（朝天开孔），绳子根本无法横穿；
  2. 第二次正面 0° 平拍，模型把餐叉画成**紧贴红塑料表面左右横躺**，没有真正刺进塑料里；
  3. 甚至一度把叉子竖着拿（4 齿上下叠放）扎进了竖直凳腿。
- **根治铁律（3D 几何提示词三要素）**：
  1. **压低机位 + 斜 45° 三分之四侧面特写**（目标立面沿对角线延伸，绝不从正上方俯拍，也绝不 0° 纯正面死拍）。
  2. **写死工具握持姿态与法向穿透方向**：例如 `held FLAT (all 4 tines aligned side-by-side horizontally)` + `hand enters from bottom-left foreground` + `pointing perpendicularly AWAY from camera straight INTO the DEAD CENTER HEIGHT of the vertical side face`。
  3. **显式写反向禁令**：`NEVER resting on the top ledge, NEVER scraping from above, ZERO holes on the top rim, NEVER touching the corner leg`。

---

## 坑 3：过程工序被模型“跳步偷懒”（凳子倒扣、网格一上来就编满）

- **现象**：做编织/缠绳/贴板这类“从无到有”的工序时，如果不写死起始为空状态与主体朝向，视频模型经常第一帧就把成品网格画满，只让两只手在成品上瞎搓一根多余绳头假装干活，或者把凳子倒扣/削掉顶部。
- **根治铁律**：
  1. **结构刚性锁死**：每一段涉及主体道具的提示词都必须写死朝向和完整度，如 `standing 100% UPRIGHT on all four legs with full flat top seat intact throughout the entire video (NEVER upside down, NEVER missing its top)`。
  2. **四宫格必须呈现真实“半成品递进”**：左上格强制写死 `ONLY the first 2 strands threaded across the mostly EMPTY lower interior gap (weaving is just starting, NOT finished yet)`，右上格才编到 50% 正在穿下一孔。

---

## 坑 4：内部装配工具画在外部“打空枪”

- **现象**：在分镜图阶段如果没看清手和钉枪的位置（当时分镜右下格把黑钉枪画在了凳子光溜溜的外顶面上），Omni 视频就会极其忠实地在凳子外顶面上“咔哒咔哒打空气”，布帘却挂在桌边压根没装进去。
- **根治铁律**：
  - **严格执行“分镜图机械安检门”**——每张 4K 四宫格生成完，必须用 `read_file` 亲自放大检查工具接触点，**机械逻辑有哪怕 1 处违背物理常识，绝不送进视频模型，立刻重修该分镜图！**
  - 内部装配必须写死“手与工具伸入腔体内部”：`reaches his right hand holding the matte-black manual staple gun INSIDE the hollow interior right beneath the inner top arch rim (NEVER resting on the outside top seat!)`。

---

## 坑 5：剪掉穿帮段后漏掉“状态交接桥”，导致配件凭空瞬移

- **现象**：v2 版本为了修掉厨房成品变形，直接从“闭合垂帘（无猫垫）”硬切进了阳光房“蝴蝶结绑帘 + 鹅黄猫垫”，观众一眼就看出少了“绑门帘 + 放垫子”两步。
- **根治铁律（状态守恒检查表）**：
  - 排剪辑表时，逐镜核对 **“上一镜尾帧状态” vs “下一镜首帧状态”**。
  - 只要两镜之间出现了**新物件或形态大变**（例如垂帘变蝴蝶结、多了黄猫垫、装上了灯带、漆干变色），中间必须有一段专门的过渡镜头展示**“人手把该变化做出来”**（如独立 8 秒桥接镜 `BRIDGE_CURTAIN`，前 4 秒拉开系蝴蝶结，后 4 秒放进软垫拍平）。

---

## 坑 6：旧废分镜图残留在参考池里造成“脏参考污染”

- **现象**：在 Google Flow 里重跑纠偏分镜图或视频时，如果不手动清掉参考栏里旧的废分镜图，模型会继续沿用旧图的错误构图（如凳顶钉枪、斜刮叉子）。
- **根治铁律**：
  - **重出任意分镜图时，参考池只能挂第一层干净资产母图（`CHAR + PROP + SCENE`）**，严禁把上一版废宫格一起塞进去。
  - **跑视频时，同样只挂“第一层干净资产 + 最终验收通过的那一张最新宫格”**（在 Flow 画廊里注意按最新时间戳/文件名核对，不要点错旧图）。

---

## 坑 7：把 2×2 四宫格喂进 Omni 时忘加全屏锁，导致输出四分屏视频

- **现象**：多模态视频模型吃到 2×2 四宫格参考图时，如果没有显式格式约束，偶发会把视频本身也渲染成带黑十字线的四分屏画面。
- **根治铁律**：
  - 每条视频提示词最顶部必须强制前置全屏锁（`scripts/omni_api_runner.py` 已自动注入）：
    ```text
    IMPORTANT FORMAT RULE: Render as ONE continuous FULL-SCREEN 9:16 vertical single-camera video edge-to-edge (NEVER split-screen, NEVER 2x2 grid, NEVER black divider lines). Use the attached reference sheets strictly for visual identity and shot progression.
    ```

---

## 坑 8：Omni 原生 ASMR 响度极低 + 局部 1–2 秒微瑕 + 中文路径报错

- **现象**：
  1. 实测 Omni 1.2 Flash 生成的原生 ASMR 音轨动态极大：**平均音量仅 `-41.4 dB`，但钉枪击发瞬态峰值冲到 `-0.5 dB`**；直接用 FFmpeg 默认 `loudnorm` 只能提到 `-23 LUFS`，手机外放听着极其发轻发闷；
  2. 8 秒视频里偶尔前 1.5–3.3 秒有轻微失手（例如叉子先碰了下凳腿、结尾 0.4 秒镜头轻微拉远），整段重抽浪费积分；
  3. Windows 中文目录（如 `d:\Antigarvity\拆解账号\...`）下 `cv2.imread()` / `cv2.imwrite()` 会直接静默返回 `None`。
- **根治铁律（已全部写进本地脚本自动化解决）**：
  1. **精准切镜保好舍坏**：先跑 `python scripts/assemble_silent_diy.py --detect-cuts clip.mp4` 拿到精确到毫秒的 `scdet` 切镜帧（例如 `1.458s` 与 `3.375s`），在 `manifest.json` 的 `assembly.cuts` 里用 `ranges: [[0, 1.458], [3.375, 7.75]]` 精准挖掉 1.9 秒微瑕，零闪帧无损保留后面 4.4 秒神级镜头！
  2. **ASMR 专用母带响度算法**：`scripts/assemble_silent_diy.py` 采用先 RMS 预提 → `tanh(1.35x)` 音乐化软削峰压住钉枪尖峰 → 二次 RMS 校准至 `0.155`（峰值锁在 `-0.7 dBFS` 以下），实测综合响度稳落在 **`-14.5 LUFS`**，滋啦烫塑料声、麻绳摩擦、钉枪咔哒、猫叫与呼噜声在手机外放粒粒分明。
  3. **Unicode 路径安全**：所有读写图均使用 `np.fromfile` + `cv2.imdecode` / `cv2.imencode` + `Path.write_bytes`。
