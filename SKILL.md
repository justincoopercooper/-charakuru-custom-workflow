---
name: charakuru-custom-workflow
description: >-
  本机定制版 Charakuru v2.0.0（Tripo + Codex/Claude + Blender VRM 1.0）角色建模工作流总控技能。
  在不改动官方 `D:\charakuru` 套件源码的前提下，接管生图后端路由（支持本地 **GPT Image Playground** CLI 自动出图与 **Google Flow** 网页端出图两种方式），
  并固化本机环境路径（Blender 5.3.1 / VRM Add-on 4.10.5 / 端口 8767 / Tripo 国际版 MCP）、积分与套餐门槛核对、账号切换、刘海绑骨截图核验与防踩坑规范。
  用户提到「charakuru」「きゃらくる」「charakuru工作流」「用 playground/google flow 跑 charakuru」「一张立绘转 VRM」「Tripo MCP 建模工作台」时触发。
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
| **通道 C（默认主路线）：混元 3D + 全本地免费平替** | **首选路线**，保颜值、零 Tripo 会员；先跑 `inspect_topology.py`：<br>• 保颜值默认：`Decimate` 20k + 紧射线 Cycles 2K Bake（头 `16.9s` / 体 `30.1s`）<br>• **纯四边面唯一实测可用方案**：**先焊接 UV 缝（`1e-4`）→ `Instant Meshes`** + 紧射线 2K Bake（`--ray-dist 0.015 --cage 0.004`） | **0 Tripo 积分**；已排除 `ReQuad` 与 `QuadriFlow`（非流形混元网格实测均失败取消）；绑骨走 `local_autorig_from_donor.py`（实测 `53` 骨 / `17/17`） |
| **通道 B（可选）：Tripo 网页版 + 本地 FBX** | 确实需要 AI 语义拆件/四边面、或想混用（如头用混元、体用 Tripo），以及多账号手动切换 | 受网页端套餐限制（Basic 限 HD v2.5 约 15 次/月下载）；**导入时 `orientation/rotation` 必须用 `[0,0,0]`** |
| **通道 A（可选）：Tripo MCP** | 已有 **Tripo 国际版 Pro+ 个人账号** 且积分充足时全自动 | 零返工参考 **`460–500` 积分**（预留 `500–700`）；`tripo_uv_unwrap` 仅限 **Pro / Advanced / Max** |

- **混元 3D 网页端默认半自动快通道（严禁死磕 Playwright）**：混元 3D 网页端的上传与纹理开关容易超时。默认将已登记的 8 张 2K 图按 `1_head/`、`2_body/` 清晰重命名放到 `<CHAR>\work\upload_hunyuan\` 并打开文件夹，提示用户手动上传生成并下载 2 个 GLB（头 + 身）；除非用户明确要求全自动，**禁止**长时间用 Playwright 反复重试网页上传/切换开关。
- **FBX 内嵌贴图后缀防坑**：`scripts/local_convert_split.py` 现已在导出 FBX 前自动检测二进制文件头并为无扩展名的打包贴图（如混元 GLB 的 `Image_0`）补全 `.jpg`/`.png` 后缀，避免 Three.js `FBXLoader.parseImage()` 返回 `undefined` 引发空白预览。
- **融合网格止损规则（防 `materials` 空转）**：`inspect_topology.py` 或 `split` 统计显示最大连通块占总面数 `> 90%`（如混元整块头/身）时，**严禁**反复导出/渲染边界检查图空转，也不得静默退回 Tripo MCP；立即一次性询问用户二选一：`A. 本轮按整件 head + 整件 body（springGroups: []）继续跑通 v1 VRM`（走 `prepare` → `local_uv_texture.py bake` 2K → `returns.json` → `assemble`），或 `B. 手动切分 / 走 Tripo 网页版语义拆分后再接回`。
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
8. **进度心跳规则**：每个子步骤切换时、以及启动耗时 > 10 秒的 Blender 或生图任务前，**必须**调用 `agent-session.mjs progress` 更新工作台状态行与百分比，避免界面长期卡在 `0%` 让用户误判为死机。
9. **比例与接缝质检门禁（严禁只看 `scale` 数字瞎猜）**：`early.mjs place` 后，**必须**同时满足：
   - 检查 `warnings` 与 `report`（官方脚本即使算出 `relative < 0.5` 或 `> 2.0` 也**只报警不拦截**，仍会写入存档）；
   - **长发/宽裙融入整件头模时的已知盲区**：`early-place.mjs` 会把 `head_neutral` 最底端（发尾）误当成 `skinBottom`（下巴/颈部底端），导致发尾接近领口时就停止下移、头部依然悬空或严重探颈（前倾十几厘米），且 `scale` 数字本身无直观大小意义。**遇到融合长发头模时，不要死信 `early.mjs place` 的自动 `X/Y` 位置**；按固定顺序 1 步到位：① 先按正面叠影脸部大小定 `scale` 与下巴接领口 `Z`；② **直接运行本技能脚本 `node <skill>/scripts/align_head_to_neck.mjs <CHAR>`**，用头颅上 38% 区域（自动剔除长发发尾）对齐身体脖子中心 `X/Y`；
   - **禁止**凭数字主观判断“头大/头小”，**必须用正/侧/背拼装截图肉眼核对两项**：① **脸部（眼睛位置与大小）**大致与原画叠影重合；② **下巴/后颈**紧贴身体领口脖子（无悬空、无穿插、侧面垂直对齐）。任一项不合格或 `warnings` 非空时，**严禁直接 `complete`**，须继续微调并出图请用户确认。
10. **整件 `head` + `body` 本地补丁提醒**：本机已在 `D:\charakuru\public\production.mjs` 与 `D:\charakuru\scripts\production.py` 做了最小兼容修改以放行整件 `head` + `body`（禁止与 `upper_body` / `lower_body` 混用）；日后升级 `D:\charakuru` 套件后需重打一次。
11. **4K 贴图烘焙与 `3d-jianmo` 可选精修交接（零副作用）**：
   - 混元原始 `raw_head.glb` / `raw_body.glb` 自带 `4096×4096`（4K）贴图，**务必保留源文件勿删**；默认脚本 `--tex-size 2048` 仅用于快速跑通流程，正式终稿或觉得贴图发糊时，随时可加 **`--tex-size 4096`**（至少头部优先 4K）原地重烘替换贴图，**不改顶点顺序、不丢头身位置与骨骼权重**。
   - 导出基础 `.vrm` 后，若追求立绘级二次元颜值，可直接交接给本机 `3d-jianmo` 技能的 Stage 4（`Standard` 色彩管理 + `lida_model_toon.py` Toon 描边 + 面部法线柔化），无需修改 `D:\charakuru` 源码。

12. **表情与“粗糙模型”回溯门禁**：
   - 官方 `expression-studio.py` 只适用于已有独立眼睑、唇缘拓扑的头模。若当前头模闭眼漏虹彩、嘴部是连续大面或 `aa` 报告 `no deformation`，就判定为当前模型不适用，不再继续堆键。
   - “Blender 本身粗糙”不是结论。必须逐层检查 `raw_head.glb → integrated.fbx → integrated.blend/review.vrm → 工作台预览`：源 GLB 粗糙是输入/重拓扑问题；GLB 平滑而 FBX 粗糙是转换、Decimate、法线或平滑组问题；VRM 平滑而工作台粗糙才查材质、灯光或缓存。
   - 工作台读取存档中的 `expression-integrated.fbx` / `review.vrm`，不是 Blender 临时窗口状态。修复 Blender 后必须重新导出 FBX/VRM、更新角色资源并重新打开预览。
   - 头部终稿不继续 Decimate；保留 4K 源头，使用平滑/自定义法线与正确 MToon 材质。表情必须在目标播放器实际设置 `blink/blinkLeft/blinkRight/aa/happy` 做 smoke test；有 morph key 或 `ready_for_review` 不等于通过。

## 六、参考文档

- **模型来源与重拓扑适配器（混元/Tripo 选型、`inspect_topology.py` 与 `Anis_lida` 实测表）**：[references/mesh-and-retopo-adapters.md](./references/mesh-and-retopo-adapters.md)
- 完整零 Pro 会员平替工作流 & 本地脚本用法：[references/local-free-pipeline.md](./references/local-free-pipeline.md)
- 双后端生图命令、Google Flow 协作流程与注册 JSON：[references/image-backends.md](./references/image-backends.md)
- 3D 三通道手册（Tripo MCP / Tripo 网页版切号与本地 FBX 接回 / 平替边界）：[references/tripo-web-and-local-fallback.md](./references/tripo-web-and-local-fallback.md)
- 需要改动哪些配置 vs 哪些不要动（含升级兼容与质检表）：[references/charakuru-patches-and-checks.md](./references/charakuru-patches-and-checks.md)
