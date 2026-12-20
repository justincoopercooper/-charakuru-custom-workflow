# Charakuru 2.0 双生图后端实操手册（GPT Image Playground & Google Flow）

本手册承接 `D:\charakuru\skills\character-images\SKILL.md` 与 `D:\charakuru\skills\tripo-agent-workflow\references\retexture-images.md` 的全部构图、涂色、方向与注册协议，仅将「调用哪种生图工具」具体落到本机的两种方式。

> **通用前置原则**
> - 在同一个角色制作周期内，尽量锁定**同一种生图后端**，避免画风与线宽跳变。
> - 每次生成严格遵守 **1 部位 × 1 方向 × 1 个体**。
> - **不要**使用第三者参考图作为生图输入；只传**元绘（原画）**、**已通过审核的正面/部位图**或（在 `materials` 第 4 步）**真实网格线框导图（`guides.front/back`）**。
> - 所有工作图与配置 JSON 先落在 `<CHAR>\work\images\`，注册验证完成后、调用 `complete` 前删除 `<CHAR>\work\images\`。

---

## 方式一：GPT Image Playground（本机 CLI，推荐自动化）

已验证本机安装路径：`D:\App\gpt生图软件\GPT Image Playground\bin\gpt-image-playground.exe`（已在 `PATH`）。

### 1. 出图前必查（保持应用打开）

在 PowerShell 5.1 中先设置 UTF-8 输出编码，再查当前模型与参数支持：

```powershell
[Console]::OutputEncoding = [Text.Encoding]::UTF8
gpt-image-playground parameters --json
```

核对以下 4 项（本机当前已实测 `gpt-image-2.6-sunburst` 全部支持）：
- `size` 选项包含 `2048x2048`（1:1 2K PNG）
- `transparent_output.enabled == true`（可用 `--transparent` 原生透明底）
- `output_format` 支持 `png`
- `reference_images.max` 足够容纳参考图数量（当前 `16`）

> **重要提醒**：`gpt-image-playground generate` 传入的 `--size`、`--quality`、`-n` 等参数会**保存为应用全局默认值**；如果用户平时常用 `1536x2048`，批量任务结束或退出前可以提示/恢复为原参数。另外，**批量任务运行期间不支持并发提交新任务**，需等当前任务完成。

### 2. 标准出图命令（PowerShell）

**① 生成正面基准（`head-front.png` / `body-front.png`）**

```powershell
# 建议放后台运行，结束后读取输出 JSON 或目录
$outDir = "<CHAR>\work\images"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

# 提示词严格沿用 D:\charakuru\skills\character-images\references\prompts.md 模板组装
gpt-image-playground generate "<完整英文提示词，保留 Genuine transparent background>" `
  --image "<元绘绝对路径>" `
  --size 2048x2048 `
  --quality high `
  --format png `
  --transparent `
  --output $outDir `
  --json
```

将 `--output` 复制到 `$outDir` 的文件重命名为对应标准名（如 `head-front.png`、`body-front.png`）；**不要移动或删除应用原始 data/images 目录里的文件**。

**② 生成其余 3 方向（左/右/背，以已审核正面为图 1）**

> 支持多 `--prompt` 批量一次提交（当同一批都使用相同 `--image` 参考图时最省心）：

```powershell
gpt-image-playground generate `
  --prompt "<left 方向完整提示词>" `
  --prompt "<right 方向完整提示词>" `
  --prompt "<back 方向完整提示词>" `
  --image "$outDir\head-front.png" `
  --image "<元绘绝对路径>" `
  --size 2048x2048 `
  --quality high `
  --format png `
  --transparent `
  --output $outDir `
  --json
```

*(若 `body` 与 `head` 参照图不同，分别提交两批；一次只跑一个批次。)*

**③ 生成三面图（`view-front.png`、`view-side.png`、`view-back.png`）**

- `view-front.png`：传入 `--image "<元绘>"` + 已确认的 `head-front.png` + `body-front.png`；
- `view-side.png`（**本人右侧，鼻尖/胸/脚尖朝画面右侧**）与 `view-back.png`：在图 1～3 基础上再追加 `--image "$outDir\view-front.png"` 锁定比例与基准线。

**④ `materials` 第 4 步：重贴图见本（按分组 `front` / `back`）**

- `--image` **第 1 张必须是** `info` 返回的 `textureGroups[].guides.front`（或 `back`）线框导图；
- `--image` **第 2 张起**放对应部位已采用的 8 视角参考图（必要时补元绘）；
- 提示词严格使用 `D:\charakuru\skills\tripo-agent-workflow\references\retexture-images.md` 的骨架，尤其 **`lower_body` 必须包含腰饰、裙/裤、腿、鞋整体**，不得脱掉衣服单画裸腿。

### 3. 中断与错误处理

- 命令中断时，应用后台仍在继续生成；用 `gpt-image-playground history <任务 ID> --json` 查结果，**不要盲目重复提交**。
- 鉴权、额度或内容审核报错（退出码 `1`）重试无效，直接告知用户。
- 真实像素核验：确认每张产出 PNG 均为正方形（推荐 `2048x2048`）、无棋盘格假透明、无文字/标注线。

---

## 方式二：Google Flow（网页端 `https://labs.google/fx/tools/flow`）

当前本机**没有** Google Flow 的本地 CLI 或 MCP 接口，因此采用「浏览器协作（若当前代理具备已登录浏览器能力）或用户手动生成后投递到指定目录」的规范流程：

### 1. 提示词必须做的 1 处关键改写

Google Flow 通常直接输出 **不带原生 Alpha 通道** 的图片。按 Charakuru 官方规范（`prompts.md`）：

- **把模板中的** `Genuine transparent background` / `actual transparent background` **全部替换为**：
  - 常规角色：`plain solid white background`
  - 角色含大量白色头发/衣物时：`plain light gray background`
- **绝对禁止**在生成后用脚本/阈值硬抠透明底（会咬坏发丝和抗锯齿轮廓）。直接以纯色白/浅灰底注册给 Charakuru 即可（官方完全支持）。
- 其余关于构图、正交视角、T-pose、脚部间隙、中性闭口表情、涂色质量描述**一字不删**。

### 2. Google Flow 操作与交付流程

1. 代理先在 `<CHAR>\work\images\flow-prompts.md` 中按步骤整理好每张图需要上传的**参考图清单**与**纯英文完整提示词**（一次只给当前阶段：先正面 2 张 → 审完再给其余 6 张 → 再给三面图 3 张；`materials` 阶段按组给前后见本）。
2. 在 Google Flow（`https://labs.google/fx/tools/flow`）中选择 **1:1 正方形** 比例与最高可用图像分辨率：
   - 若代理具备已登录浏览器工具且未被登录/验证码拦截，可在新建标签页中逐张上传参考图、粘贴提示词生成并下载；
   - **遇到登录墙、验证码或权限拦截时，立即停止并把 `flow-prompts.md` 与目标目录路径交给用户手动操作**（绝不绕过任何验证）。
3. 将下载的图片放入 `<CHAR>\work\images\`，按标准文件名命名（PNG / WebP / JPEG 均可，注册脚本会自动无损转 PNG）：
   - 部位 8 张：`head-front` / `head-left` / `head-right` / `head-back` / `body-front` / `body-left` / `body-right` / `body-back`
   - 三面图 3 张：`view-front` / `view-side` / `view-back`
   - 重贴图见本：`<group>-front` / `<group>-back`（如 `hair-front.png`、`lower-body-back.png`）
4. 代理必须先**目视质检**全部落盘图片（结构边界、方向左右、T-pose、鞋间间隙、表情中性、纯色无水印、无假棋盘格、尺寸一致），合格后再执行注册命令。

> **可选备选**：如果用户在 Antigravity 中只想快速出单张草稿，也可按用户明确指示临时使用内置 `image-generator` 或 `gemini-api`，但**注意分辨率检查**（避免静默降级到低分辨率），默认优先遵循用户指定的 **GPT Image Playground** 与 **Google Flow**。

---

## 统一注册与清理（两种后端完全一致）

### 1. 注册 8 视图 + 三面图（`images` / `image-fix`）

生成 `<CHAR>\work\images\images.json`：

```json
{
  "images": [
    { "key": "head-front", "file": "head-front.png", "prompt": "实际发送的完整提示词" },
    { "key": "head-left",  "file": "head-left.png",  "prompt": "..." },
    { "key": "head-right", "file": "head-right.png", "prompt": "..." },
    { "key": "head-back",  "file": "head-back.png",  "prompt": "..." },
    { "key": "body-front", "file": "body-front.png", "prompt": "..." },
    { "key": "body-left",  "file": "body-left.png",  "prompt": "..." },
    { "key": "body-right", "file": "body-right.png", "prompt": "..." },
    { "key": "body-back",  "file": "body-back.png",  "prompt": "..." }
  ],
  "threeViews": [
    { "view": "front", "file": "view-front.png", "prompt": "..." },
    { "view": "side",  "file": "view-side.png",  "prompt": "..." },
    { "view": "back",  "file": "view-back.png",  "prompt": "..." }
  ]
}
```

在 `D:\charakuru` 执行：

```powershell
node scripts/register-images.mjs <CHAR> "<CHAR>\work\images\images.json"
```

*（`image-fix` 阶段只写本次被标记或要求整张重绘的条目即可。）*

### 2. 注册重贴图见本（`materials` 第 4 步）

生成 `<CHAR>\work\images\references.json`：

```json
{
  "action": "references",
  "references": [
    { "id": "hair",       "view": "front", "png": "hair-front.png" },
    { "id": "hair",       "view": "back",  "png": "hair-back.png" },
    { "id": "head",       "view": "front", "png": "head-front.png" },
    { "id": "head",       "view": "back",  "png": "head-back.png" },
    { "id": "upper_body", "view": "front", "png": "upper-body-front.png" },
    { "id": "upper_body", "view": "back",  "png": "upper-body-back.png" },
    { "id": "lower_body", "view": "front", "png": "lower-body-front.png" },
    { "id": "lower_body", "view": "back",  "png": "lower-body-back.png" }
  ]
}
```

*(有 `accessories` 分组时补上对应两项；无则省略。)*

在 `D:\charakuru` 执行：

```powershell
node scripts/tripo-project.mjs <CHAR> "<CHAR>\work\images\references.json"
```

并把实际发送的各分组提示词保存至 `<CHAR>\work\retexture-prompts.md`。

### 3. 注册后清理

核对脚本输出数量、key/view 与宽高无误后，在调用 `agent-session.mjs complete` **之前**删除临时目录 `<CHAR>\work\images\`：

```powershell
Remove-Item -Recurse -Force "<CHAR>\work\images"
```
