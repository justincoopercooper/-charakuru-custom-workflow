# Charakuru 2.0：3D 三通道实操手册（Tripo MCP / Tripo 网页版 / 本地免费平替）

Charakuru v2.0.0 **原生内置了本地 FBX 导入接口**（无需改动 `D:\charakuru` 源码），因此 3D 阶段（白模、分割、UV、贴图、绑骨）可以根据账号等级与积分情况自由切换三条通道——甚至可以**同一个角色里混用**（例如白模走 Tripo 网页或混元 3D，UV/分割走本地 Blender）。

> **如实说明：Tripo 免费网页账号的真实边界**
> - 改走 **Tripo 网页版**确实能避开 **MCP 通道限制**（例如 MCP 不可用网页试用次数、不可用国内版），也能让你在**自己已有的不同账号之间手动切换**。
> - 但 **网页版免费账号（Basic）本身仍有平台级限制**：按 Tripo 官方 `credit-rules.md`，Basic 导出仅限 HD v2.5（约 15 次/月），`Smart Mesh P2`、部件分割（Segmentation）与 `Smart UV` 在部分操作上会弹付费墙。
> - **合规与安全底线**：AI **绝不**代输密码、自动注册小号、或绕过登录墙/验证码/防爬风控；遇到登录、验证码或付费墙弹窗时立即暂停，由用户自己决定登录/切号、手动操作，或转入 **通道 C（本地 Blender 免费平替）**。

---

## 通道 A：Tripo Studio MCP（Pro+ 国际版账号，全自动）

条件：已授权 `tripo` MCP 的个人国际版账号（**Pro 及以上套餐**支持 `tripo_uv_unwrap`，建议单角色预留 `500–700` 积分）。
- 直接遵循官方 `D:\charakuru\skills\tripo-agent-workflow\SKILL.md` 与 `avatar-rigging\SKILL.md`。
- 换号命令（网页切号不会同步 Codex！）：
  ```powershell
  codex mcp logout tripo
  codex mcp login tripo
  ```

---

## 通道 B：Tripo 网页版（`studio.tripo3d.ai` / 国内版）+ 本地 FBX 接回 Charakuru

当 MCP 受账号等级/区域限制，或你想在不同角色之间手动切换网页账号时使用。

### 1. 网页端与多角色切号标准流程

1. **当前角色保持同一网页账号完成导出**（避免资产分散找不到），所有导出 FBX 先落到 `<CHAR>\work\web-tripo\` 并记录文件名。
2. **切到下一个角色前手动切号**：
   - 在浏览器打开 `https://studio.tripo3d.ai/`（或国内版），退出当前账号并登录下一个账号（自己完成验证码/二次验证）。
   - 如果需要 AI 协作点网页按钮：确认当前已登录标签页可见、无验证码拦截后，AI 只在**用户已登录的会话**里协助上传对应图片/FBX、填写参数与下载导出；**绝不**自动登出/填表登录或绕过付费墙。
   - **导出预设铁律**：从 Tripo 网页版导出 FBX 时，选择 **Blender 预设 + Embedded 内嵌贴图**；从网页端保存的 FBX 一律用 **`orientation/rotation: [0,0,0]`** 导入 Charakuru（不要套用 MCP 的 `[0,0,-90]`！）。

### 2. 逐步接回 Charakuru 的精确本地命令

*(全部在 `D:\charakuru` 目录执行，`<CHAR>` 为 `agent-session.mjs begin` 返回的角色 ID `c_...` 或角色目录路径。)*

#### Step 3a：头/体白模导入（替代 `models` / `regenerate` 的 MCP）

在网页端分别上传头部 4 视图（`head-front/left/back/right`）与身体 4 视图（`body-front/left/back/right`），建议关闭贴图省额度（若免费/基础号仅能下 HD 模型也可先下 HD FBX，后续用通道 C 重拓扑）。

保存为 `<CHAR>\work\web-tripo\head.fbx` 和 `body.fbx`，写 `candidates.json`：

```json
{
  "action": "candidates",
  "candidates": [
    { "source": "head", "fbx": "head.fbx", "orientation": [0, 0, 0] },
    { "source": "body", "fbx": "body.fbx", "orientation": [0, 0, 0] }
  ]
}
```

执行注册：

```powershell
node scripts/tripo-project.mjs <CHAR> "<CHAR>\work\web-tripo\candidates.json"
```

*(也可改用 `node scripts/tripo-receive.mjs - <CHAR>` 传入 `[{"role":"head","file":"...","orientation":[0,0,0]}]`；单部位重做时只写 `head` 或 `body` 即可。)*

#### Step 4a：部件分割导入（替代 `tripo_segment_model`）

在网页端对头、体分别执行分割后导出 Blender FBX（`head-seg.fbx`、`body-seg.fbx`），写 `segmented.json`：

```json
{
  "action": "segmented",
  "segmented": [
    { "source": "head", "fbx": "head-seg.fbx", "orientation": [0, 0, 0] },
    { "source": "body", "fbx": "body-seg.fbx", "orientation": [0, 0, 0] }
  ]
}
```

执行注册与分析：

```powershell
node scripts/tripo-project.mjs <CHAR> "<CHAR>\work\web-tripo\segmented.json"
node scripts/tripo-project.mjs <CHAR> analyze
node scripts/tripo-project.mjs <CHAR> overview
```

随后按官方流程目视 `work/overview/` 图片写 `classify.json`（**重点检查刘海/鬓角是否独立入 `springGroups`！**），再执行：

```powershell
node scripts/tripo-project.mjs <CHAR> "<CHAR>\work\classify.json"
node scripts/tripo-project.mjs <CHAR> prepare
```

#### Step 4b：UV + 贴图返回导入（替代 `tripo_uv_unwrap` + `tripo_texture_model`）

对 `prepare` 导出的每个分组 FBX（`hair` / `head` / `upper_body` / `lower_body` / `accessories`）：
1. 按 `references/image-backends.md` 用 **Playground 或 Google Flow** 画好前后见本并注册（`references.json`）；
2. 在 Tripo 网页端上传对应分组 FBX → 执行 Smart UV → 用前后见本生成贴图 → 导出 `4096` 内嵌贴图 FBX（`hair-ret.fbx`、`head-ret.fbx` 等）；
3. 写 `returns.json`（**注意先导入检查朝向，网页导出的 FBX 默认 `rotation: [0, 0, 0]`**；若发现差 90° 朝向再微调 `rotation`）：

```json
{
  "action": "returns",
  "returns": [
    { "id": "hair",       "fbx": "hair-ret.fbx",       "resources": [], "rotation": [0, 0, 0] },
    { "id": "head",       "fbx": "head-ret.fbx",       "resources": [], "rotation": [0, 0, 0] },
    { "id": "upper_body", "fbx": "upper-body-ret.fbx", "resources": [], "rotation": [0, 0, 0] },
    { "id": "lower_body", "fbx": "lower-body-ret.fbx", "resources": [], "rotation": [0, 0, 0] }
  ]
}
```

执行注册与组装：

```powershell
node scripts/tripo-project.mjs <CHAR> "<CHAR>\work\web-tripo\returns.json"
node scripts/tripo-project.mjs <CHAR> assemble
```

接着运行 `node scripts/early.mjs place <CHAR>` 完成头身粗对齐。

#### Step 5：绑骨 FBX 导入（替代 `tripo_rig_model`）

1. 先导出 Charakuru 对齐后的头身 FBX：
   ```powershell
   node scripts/rig.mjs export <CHAR>
   ```
   产物在 `<CHAR>\work\rig\head-body.fbx`。
2. 在 Tripo 网页端上传 `head-body.fbx`，选择 **Humanoid / VRM 骨骼** 自动绑骨，导出 `rig-web.fbx`（Blender 预设）。
3. 用本地 `--fbx` 接回 Charakuru（**网页端导出务必加 `--orientation 0,0,0`**）：
   ```powershell
   node scripts/rig.mjs bones <CHAR> --fbx "<CHAR>\work\web-tripo\rig-web.fbx" --orientation 0,0,0
   node scripts/rig.mjs weights <CHAR>
   # 按 avatar-spring-setup 完成摆动骨骼后：
   node scripts/rig.mjs finish <CHAR>
   ```

> **提示**：后续第 6 步表情（`expressions`）与第 7 步测试/导出 VRM 1.0 **全部在本地 Blender 执行，0 Tripo 积分**。

---

## 通道 C：全本地免费平替（完全不买 Tripo 会员！）

当网页端某一步被会员付费墙锁死（如 Smart UV / 部件分割 / Smart Mesh P2 下载），直接用本机已安装工具完成该步，产物同样用**上面通道 B 的完全相同本地命令**塞回 Charakuru：

| 被锁步骤 | 本机免费平替方案（已核验本机存在） | 接回接口 |
| --- | --- | --- |
| **生成白模**（头/体） | 混元 3D 网页端（`3d.hunyuan.tencent.com`，开启纹理生成下高模 GLB）→ Blender 转为 FBX（参考本机 `3d-jianmo` 技能）；或 Tripo 网页免费额度下载 HD FBX | `candidates`（`orientation: [0,0,0]`） |
| **重拓扑**（取代 Smart Mesh 四边面） | 本机 `D:\yuri-tools\apps\instant-meshes\Instant Meshes.exe`（重拓扑前先在 Blender `Merge by Distance` 焊接 UV 缝，避免炸成浮岛） | 输出干净四边面后再做分割/UV |
| **部件分割**（取代 `Segmentation`） | Blender 5.3.1 原生 `Edit Mode → Separate by Loose Parts` 或按选区手工拆分 `hair` / `head` / `body` / `skirt` / `accessories`（**顺便能精准分离刘海！**） | `segmented`（`orientation: [0,0,0]`） |
| **智能 UV**（取代 `tripo_uv_unwrap`） | Blender 5.3.1 原生 **`Smart UV Project` + `Pack Islands`**（零成本，无 Pro 门槛） | 进下一步贴图 |
| **贴图渲染**（取代 `tripo_texture_model`） | ① 若源模型来自混元 3D **带纹理高模**：Blender **Cycles Bake**（`max_ray_distance` 收紧防刘海串色）烘到新 UV 上；<br>② 若源模型为无纹理白模：在 Blender 用已画好的 `front`/`back` 见本图做正交投影烘焙（`UV Project` / 纹理绘制），保存带内嵌贴图 FBX | `returns`（`rotation: [0,0,0]`，**顶点数与拓扑必须保持与 `prepare` 导出的分组 FBX 一致！**） |
| **自动绑骨**（取代 `tripo_rig_model`） | 本机 `D:\anime-character-studio\assets\clean_core\` 参考骨架对齐，或免费 **AccuRIG / Mixamo** 导出带 VRM/标准人形骨 FBX（注意：Charakuru `rig.mjs bones` 会检查 `requiredBones` 是否齐全，缺失会报 `missingBones`） | `rig.mjs bones --fbx ... --orientation 0,0,0` |

> **关键坑位**：Charakuru 的 `assemble` 步骤会把 `returns` 里的 **UV 和材质**贴回原始分段网格，因此用 Blender 做本地 UV/贴图平替时，**只改 UV 与贴图材质，绝不要重新做体素化/删减面或打乱分组 FBX 的顶点拓扑！**
> 若你打算彻底跳过 Charakuru 的分段/回贴限制、直接走「混元带纹理高模 + Instant Meshes + Cycles 烘焙 + Lida-V 精修」，可直接切换使用你本机已有的 **`3d-jianmo`** 技能。
