---
name: charakuru-custom-workflow
description: >-
  Use when 用户使用 Charakuru / きゃらくる 工作台、一张立绘转 VRM、Tripo MCP 建模、Playground 或 Google Flow 角色出图，或排查混元高模减面、2K/4K 烘焙模糊、UV 降档、刘海绑骨、参考图缺失、神态不像、闭眼漏虹膜、口型或视线异常，以及与 3d-jianmo 联合制作角色时。
---

# Charakuru 2.0 定制工作流（Playground + Google Flow 双生图后端）

本技能是 `D:\charakuru` 官方 v2.0.0 套件的**外置定制层**：保留官方 8 个内置 Skills（`D:\charakuru\skills\*`）与脚本原样不动（方便日后无缝升级套件），仅替换/扩展本机实际环境差异、生图后端路由与实战质检门禁。

## 一、本机已验证环境映射

| 组件 | 路径 / 配置 | 备注 |
| --- | --- | --- |
| Charakuru v2.0.0 套件根目录 | `D:\charakuru` | 纯英文短路径，同步盘外；工作台请求命令**必须**在此目录执行 |
| 本地工作台地址 | `http://127.0.0.1:8767/app/` | `8766` 被本机其他进程占用；双击 `D:\charakuru\start-windows.cmd` 会自动探测/顺延至 `8767` |
| 角色数据目录 | `%APPDATA%\Charakuru\characters` | 独立于套件目录，升级套件不丢角色 |
| Blender（>= 5.2） | `E:\steam\steamapps\common\Blender\blender.exe`（5.3.1） | 已写入用户环境变量 `BLENDER`；旧终端/Codex 窗口需重启读取 |
| VRM Add-on for Blender | `bl_ext.blender_org.vrm`（`4.10.5`） | `--factory-startup` 下已验证可加载并导出 VRM 1.0 |
| Tripo Studio MCP | `https://msapi.tripo3d.ai/mcp`（server 名 `tripo`） | 仅支持 **Tripo 国际版个人空间**；Codex 与 Claude Code 的 OAuth 凭证相互独立 |
| 生图后端 A（默认自动化） | `gpt-image-playground`（`D:\App\gpt生图软件\GPT Image Playground\bin\gpt-image-playground.exe`） | 已在 `PATH`，需保持应用运行；当前模型支持原生透明底与 `2048x2048` / `2880x2880` |
| 生图后端 B（网页端 / 备选） | Google Flow（`https://labs.google/fx/tools/flow`） | 无本地 CLI；通过已登录浏览器协作或用户下载放入 `CHAR/work/images/` |

> **不要重复安装官方 `tripo-studio-mcp` 技能，也不要把 `D:\charakuru\skills\*` 复制到全局目录。** 官方 `agent-session.mjs begin` 会直接指向套件内的 Skill 路径。

## 二、执行前必查（按请求类型）

**先确认角色、版本和交付目标。** 无有效工作台请求时只做离线副本，保留原存档、源 GLB、原回传、未加表情和已集成的 Blend；不复用过期请求，不登记、不发送工作台进度、不声称已更新工作台。以下会话操作只适用于有效请求。

**所有头模先保原件，静态也一样。** 先读 [烘焙与表情验收](./references/bake-and-expression-checks.md)。留源 GLB、原始逐面角 UV、Base Color 和同机位眼口基线。头模和未知输入默认不焊接、不减面、不自动展 UV。旧网格已经降档则回源另起制作副本；不得用更大的贴图冒充几何恢复。只改贴图不等于表情合格。

**头模制作、返修或新增表情先读并执行[中性头模五步门禁](references/neutral-gate.md)。** ① 保留原高模和原五官 → ② 按官方立绘或指定原设修颧部、双颊、下颌、侧貌 → ③ 精修眉眼、鼻唇、刘海、发色层次与材质描边 → ④ 展示中性实渲，停下等用户确认当前版本还原度与美观 → ⑤ 只在独立副本做局部眼口拓扑和表情。`scripts/neutral_gate.py` 顺序登记，续作查 `status`。未经确认禁止提前试切、试绑表情或建键；“继续”和工作台状态不放行。

**与 `3d-jianmo` 联合时本技能总控。** 先读 [联合交接](./references/face-handoff.md)。Charakuru 管参考、项目、保真、骨架映射、表情绑定、导出与播放器；`3d-jianmo` 管带发头型、整身和饰品装配、原画轮廓、Toon 精修、眼口结构与动作检查。共用同一份中性审查记录。不复用旧角色键，不把贴图切换当作真实闭眼。已有高模不重新生成。

收到工作台复制的请求文后：

1. 在 `D:\charakuru` 目录执行请求末尾的启动命令：
   ```powershell
   Set-Location "D:\charakuru"
   node scripts/agent-session.mjs begin http://127.0.0.1:8767 <requestId>
   ```
   （如端口不同，以请求文里的 URL 为准；若不传 URL，`agent-session.mjs` 会自动扫描 `8766–8775`。）
2. **先读 `D:\charakuru\AGENTS.md` 以及 `begin` JSON 中 `read` 数组列出的官方 Skills**；随后按以下规则接管生图步骤与质检门禁。
3. **不要**直接手改 `project.json`，不要擅自修改 `D:\charakuru\scripts\*`，进度汇报与收尾严格调用 `agent-session.mjs progress / complete / fail`。

## 三、生图步骤定制路由（`images` / `image-fix` / `materials` 第 4 步重贴图见本）

本机 Codex 若走第三方 `custom` 提供商，可能不提供内置 `image_gen`。因此涉及出图的 3 类任务统一在以下两种后端中选择（**同一次角色制作内保持同一后端，不混用画风**）：

- **每次开始新角色前，必须先问用户本次生图走 `GPT Image Playground` 还是 `Google Flow`**（不要替用户默认跳过选择）。
- **可拆卸小件分建原则**：大蝴蝶结、发夹、武器、头冠等易粘连小件，优先在 Step 2 **单独出干净图并独立生成 3D / 直接建模**，不要和头部/身体主体粘死；主体脸部与服装细节优先交给混元 3D 高还原生成。
- 详细命令、提示词改写、透明底/白底规则、文件命名与注册 JSON 见 **[references/image-backends.md](./references/image-backends.md)**。

| 后端 | 透明底能力 | 推荐尺寸 | 调用方式 |
| --- | --- | --- | --- |
| **GPT Image Playground** | ✅ 支持 `--transparent`（以 `parameters --json` 为准） | `2048x2048`（1:1 2K PNG） | 本机 CLI `gpt-image-playground generate`（放后台跑、单批次限制） |
| **Google Flow** | ⚠️ 视网页模型输出（通常无原生 Alpha） | 1:1 正方形高分 PNG/WebP | 浏览器打开 `https://labs.google/fx/tools/flow` 生成；若无透明底，**提示词把透明底改为纯白/浅灰底，严禁代码硬抠图** |

**不可妥协的出图与注册铁律：**
1. **1 次 1 部位 1 方向 1 个体**，先做好并检查「正面」基准，再生成其余 3 方向。
2. **头部（含全部头发，去除脖子/肩/衣）** 必须真正面、双眼水平、中线垂直、自然闭口中性表情；**身体（含脖子/手脚/鞋，去除头与全部头发）** 必须严格 **T-pose**、双脚略开与胯同宽（正背面两鞋之间留出可见背景间隙）。
3. **三面图**（`front` / `side` 本人右侧 / `back`）仅用于头身比例对齐，不得反向覆盖部位图基准。
4. 工作文件放 `CHAR/work/images/`，注册分别走：
   - `images` / `image-fix`：`node scripts/register-images.mjs <CHAR> <CHAR>/work/images/images.json`
   - `materials` 重贴图见本：`node scripts/tripo-project.mjs <CHAR> <CHAR>/work/images/references.json`
5. 注册核对数量、尺寸与方向无误后，**在 `complete` 前删除 `CHAR/work/images/`**（失败中断时保留以便续跑）。
6. `prompt` 字段记录**实际发送的完整提示词**；`materials` 见本额外将提示词留存到 `CHAR/work/retexture-prompts.md`。
7. **防无限重刷硬上限（禁止在生图阶段空耗 1–2 小时）**：
   - 严格按 **正面基准定稿 → 再并行/顺序生成左/右/背三向**，未锁死正面绝不盲目批量重刷 4 向。
   - **单部位单方向最多重试 1 次（合计 ≤ 2 张）**：第 1 张只按硬性缺陷检查（朝向错 / 没 T-pose / 缺肢体 / 脸发粘到身体 / 双脚并拢），**不做吹毛求疵的反复微调**；重试 1 次仍不达标**立刻停手**把 2 张对比发给用户拍板或手动微修，严禁自动连刷 5–10 轮。
   - 仅当出现明显硬缺陷时才重生成，其余细微瑕疵（如发梢小差、褶皱略异）直接放行，留给 3D 阶段消化。

## 四、3D 建模阶段路由（默认混元 3D + 本地平替；Tripo 仅按需可选）

Charakuru v2.0.0 **原生内置了本地 FBX 接回接口**（`tripo-project.mjs` 的 `candidates` / `segmented` / `returns` 与 `rig.mjs bones --fbx`），无需改动官方源码。**每个原始 3D 模型进入工作流前，先跑 `scripts/inspect_topology.py` 体检并按输出路由。** 完整对比与实测数据见 **[references/mesh-and-retopo-adapters.md](./references/mesh-and-retopo-adapters.md)** 与 **[references/local-free-pipeline.md](./references/local-free-pipeline.md)**。

| 通道 | 适用场景 | 成本与门槛 |
| --- | --- | --- |
| **通道 C：混元 3D + 本地保真** | 原头保留高模、原 UV 和底色；满足条件直接 `reuse`，不必重烘。身体及非脸分件另评预算，2K 仅预览。 | **0 Tripo 积分**；骨架拟合通过不代表面部可活动。 |
| **通道 B（可选）：Tripo 网页版 + 本地 FBX** | 确实需要 AI 语义拆件/四边面、或想混用（如头用混元、体用 Tripo），以及多账号手动切换 | 受网页端套餐限制（Basic 限 HD v2.5 约 15 次/月下载）；**导入时 `orientation/rotation` 必须用 `[0,0,0]`** |
| **通道 A（可选）：Tripo MCP** | 已有 **Tripo 国际版 Pro+ 个人账号** 且积分充足时全自动 | 零返工参考 **`460–500` 积分**（预留 `500–700`）；`tripo_uv_unwrap` 仅限 **Pro / Advanced / Max** |

- **混元 3D 网页端默认半自动快通道（严禁死磕 Playwright）**：混元 3D 网页端的上传与纹理开关容易超时。默认将已登记的 8 张 2K 图按 `1_head/`、`2_body/` 清晰重命名放到 `<CHAR>\work\upload_hunyuan\` 并打开文件夹，提示用户手动上传生成并下载 2 个 GLB（头 + 身）；除非用户明确要求全自动，**禁止**长时间用 Playwright 反复重试网页上传/切换开关。
- **FBX 内嵌贴图后缀防坑**：`scripts/local_convert_split.py` 现已在导出 FBX 前自动检测二进制文件头并为无扩展名的打包贴图（如混元 GLB 的 `Image_0`）补全 `.jpg`/`.png` 后缀，避免 Three.js `FBXLoader.parseImage()` 返回 `undefined` 引发空白预览。
- **融合网格止损**：最大连通块占面数 `> 90%` 只提示检查，不能据此断言眼口融合。新做分组时确认整件静态 `head` + `body`（`springGroups: []`）或手动/语义拆分；既有分组重烘不重复询问。拆件不等于有眼睑、唇缘，不静默切换付费通道。
- **网页多角色切号与合规底线**：AI **绝不**代输密码、自动注册小号、或绕过登录墙/验证码/付费墙。切号流程为：先完成当前角色导出 → **用户在浏览器手动退出旧号并登录新号（自行过验证）** → AI 在已登录会话中协作上传/下载 FBX（或直接给出操作清单）→ 落盘至 `<CHAR>\work\web-tripo\` 后用 `tripo-project.mjs` / `rig.mjs bones --fbx` 接回。
- **MCP 切号与查额度提醒**：`tripo` MCP 不暴露查余额/套餐/邮箱接口，网页端切号不会同步 Codex；MCP 换号需在 PowerShell 执行 `codex mcp logout tripo; codex mcp login tripo` 并新开 Codex 会话（桌面端重复报 `auth required` 同样如此处理）。
- **本地平替拓扑红线**：用 Blender 自做 `returns`（UV + 贴图）接回 Charakuru 时，**只能改 UV 与材质贴图，严禁重网格或改变 `prepare` 导出的顶点拓扑**。若全程走混元 3D + Instant Meshes，直接配合本机 `3d-jianmo` 技能更顺手。

## 五、实战修正与避坑清单（相对原版 Charakuru v2.0）

详细改动边界（哪些**不用改**、哪些**推荐只做轻量配置**）见 **[references/charakuru-patches-and-checks.md](./references/charakuru-patches-and-checks.md)**。核心规则：

1. **工作台设置切换为自定义生图模式**：在 `http://127.0.0.1:8767/app/` 设置中切到简体中文，Agent 选 `Codex`（或 `Claude`），若使用 `Claude` 需把图像生成方式选为 `custom`（自定义）；使用 `Codex` 时则由本技能直接接管生图步骤，避免误用无生图能力的 `custom` API 模型。
2. **刘海 / 碎发绑骨防漏检（来自原视频评论区高频踩坑）**：
   - 在 `materials` 的 `classify.json` 审查 `overview` 截图时，**单独确认前额刘海/鬓角等需要摆动的发束是否单独成组并列入 `springGroups`**（不要被默认忽略）；
   - 在 `rig` 完成后检查 `warnings` 与摆动预览图，明确向用户汇报刘海/前发是否有物理骨、以及是否受限于模型拓扑粘连在头壳上。
3. **不擅自改写官方套件脚本**：`D:\charakuru\scripts\*` 和 `D:\charakuru\skills\*` 保持原版；所有定制约束放在本技能或每次的请求附加说明里。
4. **注意 `image-gen` 后的跨目录协作**：`gpt-image-playground` 的输出文件在应用数据目录，**只读勿删改**，使用 `--output <CHAR>\work\images` 复制出来后再注册。
5. **工作台预览空白 / 统计显示 `—` 速查**：网格检查页默认渲染纯灰素模（`#c4c7cd`，贴图仍在文件内）；若两栏全空，先查 `/api/characters/<CHAR>/early` 与 FBX 内嵌贴图 `RelativeFilename` 是否缺失 `.jpg`/`.png` 扩展名（`early-3d.mjs` 会静默吞掉 `parseModel` 报错），禁止盲目重启服务或重新生成模型。
6. **提速硬规则（防“token 快但进度慢”）**：同类改动合并进 **1 个脚本、1 次 Blender 运行**；同一方案连续 2 轮未收敛**立即止损换路线**（如网页自动化卡顿直接切手动上传）；跳过重复哈希校验、冗余子代理自审与长篇汇报，关键节点只出必要预览图。
7. **生图防膨胀规则**：`images` / `image-fix` 阶段**默认跳过**官方 `reference-research.md` 里的 Pinterest 联网搜图（除非用户明确要求）；每批出图最多做 **1 轮拼图总览质检** 和 **1 轮局部返修**，禁止逐部位反复裁切放大（如 `check-face`/`check-face-2`/`check-hands`/`check-hl` 等）长时间空转。
8. **进度心跳规则**：仅有效请求内，每个子步骤切换时、以及启动耗时 > 10 秒的 Blender 或生图任务前，调用 `agent-session.mjs progress` 更新工作台状态行与百分比。离线不调用。
9. **比例与接缝质检门禁（严禁只看 `scale` 数字瞎猜）**：`early.mjs place` 后，**必须**同时满足：
   - 检查 `warnings` 与 `report`（官方脚本即使算出 `relative < 0.5` 或 `> 2.0` 也**只报警不拦截**，仍会写入存档）；
   - **长发/宽裙融入整件头模时的已知盲区**：`early-place.mjs` 会把 `head_neutral` 最底端（发尾）误当成 `skinBottom`（下巴/颈部底端），导致发尾接近领口时就停止下移、头部依然悬空或严重探颈（前倾十几厘米），且 `scale` 数字本身无直观大小意义。**遇到融合长发头模时，不要死信 `early.mjs place` 的自动 `X/Y` 位置**；按固定顺序 1 步到位：① 先按正面叠影脸部大小定 `scale` 与下巴接领口 `Z`；② **直接运行本技能脚本 `node <skill>/scripts/align_head_to_neck.mjs <CHAR>`**，用头颅上 38% 区域（自动剔除长发发尾）对齐身体脖子中心 `X/Y`；
   - **禁止**凭数字主观判断“头大/头小”，**必须用正/侧/背拼装截图肉眼核对两项**：① **脸部（眼睛位置与大小）**大致与原画叠影重合；② **下巴/后颈**紧贴身体领口脖子（无悬空、无穿插、侧面垂直对齐）。任一项不合格或 `warnings` 非空时，**严禁直接 `complete`**，须继续微调并出图请用户确认。
10. **整件 `head` + `body` 本地补丁提醒**：本机已在 `D:\charakuru\public\production.mjs` 与 `D:\charakuru\scripts\production.py` 做了最小兼容修改以放行整件 `head` + `body`（禁止与 `upper_body` / `lower_body` 混用）；日后升级 `D:\charakuru` 套件后需重打一次。
11. **4K 烘焙与可选精修**（执行前读 [操作及阻断条件](./references/bake-and-expression-checks.md)）：
   - 每组传 `--project <project.json>`，正式至少 4096，不降源分辨率。优先 `reuse --role head`，确需重烘且同源匹配才用 `bake --role head --keep-uv`。头部 Smart UV 和 `--face-config` 仅独立预览。不能用 `--role part` 绕开脸部保护。
   - 检查每组 `.bake.json`、实际内嵌 JPEG/PNG、官方回贴前后逐面角 UV、集成 FBX、重开 Blend 和 VRM 实际材质引用。用 `head_detail.py` 比较两眼和嘴部，同机位审查投射、边缘和外观。无警告不等于无变化。
   - 在绑骨和最终导出前的制作副本接 `3d-jianmo` Stage 4，校准脸型、法线和描边。最终 VRM 用 MToon 重开对照；不要在已登记 VRM 上直接覆写。

12. **表情与“粗糙模型”回溯门禁（混元高模头模直连 `charakuru-jianmo` Pass 3 + Pass 4 通道）**：
   - 官方 `expression-studio.py` / `skin-blink-mask.json` 只适用于已有独立规范眼睑与唇缘拓扑的 Tripo 拆件头模；三路实测证明将其直接套在混元凸眼球与单层唇缝上会出现全闭眼紫瞳微漏、外眼角叠乱与嘴缘 UV 裂点。
   - **混元 3D 高模头模的唯一推荐表情通道**：在不改动 `D:\charakuru` 源码的前提下，直接调用本机 `charakuru-jingxiu` 技能的两步通用脚本——**Pass 3（`pass3_open_topology.py`，4K AI 无刘海内脸 + 二面角分脸/发 + 法线驱动无限锐利二值赛璐珞头发 + 流形眼口开窗）** + **Pass 4（`pass4_expressions.py`，VRoid 浅弧微凹眼球内收 `2.85 mm` + 眼睑纯切向滑移 + 焊接 UV 缝纤细闭眼线 + 3 环水密内卷 3D 唇腔与独立 3D 上牙/舌头 + 默认无损 `< 100 MB` 瘦身封箱，构建仅 ~6 秒）**，并通过 **全 6 视角（`0° / ±38° / +60° / ±90°`）与 `reset_err_mm = 0.000000`** 验收后，再接回 Charakuru 做绑骨、SpringBone 物理与 VRM 1.0 导出。
   - 分开排查结构、形态键、绑定及显示。用 `scripts/check_charakuru_vrm.py` 检查指定材质和目标预设，并运行官方校验。`aa` 零位移、`happy` 缺绑定、闭眼漏虹膜分别处理；结构缺失禁止堆键、藏眼球或用肤色片遮盖。官方 warning 和 `ready_for_review` 不是验收结论。
   - “Blender 本身粗糙”不是结论。必须逐层检查 `raw_head.glb → integrated.fbx → integrated.blend/review.vrm → 工作台预览`：源 GLB 粗糙是输入/重拓扑问题；GLB 平滑而 FBX 粗糙是转换、Decimate、法线或平滑组问题；VRM 平滑而工作台粗糙才查材质、灯光或缓存。
   - 工作台读取登记的 FBX / VRM，不读取 Blender 临时状态。只有经授权且有有效请求时才通过官方流程回写、重开预览并复验；离线版明确标示未登记。
   - 头部终稿不继续 Decimate；保留 4K 源头，使用平滑/自定义法线与正确 MToon 材质。表情必须在目标播放器实际设置 `blink/blinkLeft/blinkRight/aa/happy` 做 smoke test；有 morph key 或 `ready_for_review` 不等于通过。

## 六、参考文档

- 与 3d-jianmo 的头身、外观与表情交接：[references/face-handoff.md](./references/face-handoff.md)
- 正式贴图、面部优先重烘、表情结构检查和 VRM 预检：[references/bake-and-expression-checks.md](./references/bake-and-expression-checks.md)
- **模型来源与重拓扑适配器（混元/Tripo 选型、`inspect_topology.py` 与 `Anis_lida` 实测表）**：[references/mesh-and-retopo-adapters.md](./references/mesh-and-retopo-adapters.md)
- 完整零 Pro 会员平替工作流 & 本地脚本用法：[references/local-free-pipeline.md](./references/local-free-pipeline.md)
- 双后端生图命令、Google Flow 协作流程与注册 JSON：[references/image-backends.md](./references/image-backends.md)
- 3D 三通道手册（Tripo MCP / Tripo 网页版切号与本地 FBX 接回 / 平替边界）：[references/tripo-web-and-local-fallback.md](./references/tripo-web-and-local-fallback.md)
- 需要改动哪些配置 vs 哪些不要动（含升级兼容与质检表）：[references/charakuru-patches-and-checks.md](./references/charakuru-patches-and-checks.md)
