# Charakuru 2.0 完整平替工作流（零 Pro 会员 / 免费额度 + 本机脚本实测通过）

本文把官方 **Charakuru v2.0.0** 的 **7 个步骤**逐一对照，保留工作台 UI、`project.json` 数据结构、Blender 权重转移/物理骨/表情/VRM 1.0 导出全套体验，仅将**需要 Pro+ 套餐或 MCP 权限的高权限操作**替换为**已在本机实测通过的免费工具与 3 个自研脚本**。

---

## 一、原版 7 步 vs 免费/本地平替总表

| 原版步骤 | 原版高权限/收费操作 | 免费/本地平替方案 | 所需 Tripo 积分 |
| --- | --- | --- | --- |
| **1. Source** 元绘上传 | 无（本地工作台） | **原样保留**：`http://127.0.0.1:8767/app/` | **0** |
| **2. Images** 8 视图 + 三面图 | Claude 操 Tripo 网页 / Codex 内置生图 | **`GPT Image Playground` CLI**（`2048x2048` 透明底）或 **Google Flow**（纯白/浅灰底） | **0** |
| **3. Mesh Check** 头/体白模 | **Tripo MCP Smart Mesh P2**（需 Starter+、`200` 积分） | **混元 3D 网页端**（开启纹理直出 GLB）或 **Tripo 网页免费/基础号 HD FBX** → **`scripts/local_convert_split.py convert`** | **0** |
| **4a. 分割** `Segmentation` | **Tripo MCP 分割**（付费限定、`80` 积分） | **`scripts/local_convert_split.py split --weld 0.0001`**（按松散部件拆件；粘连时 Blender 手动切分刘海/裙摆） | **0** |
| **4b. 智能 UV** `Smart UV` | **Tripo MCP `tripo_uv_unwrap`**（**仅 Pro+ 限定**、`100` 积分） | **`scripts/local_uv_texture.py`** 内置 Blender 5.3.1 `smart_project + pack_islands`（**严格保持原顶点/面拓扑**） | **0** |
| **4c. 贴图渲染** `Texture` | **Tripo MCP `tripo_texture_model`**（`100` 积分） | 同上 **`local_uv_texture.py`**：<br>• `bake`：从混元带纹理高模 Cycles Bake（推荐）<br>• `project`：用前后见本图正交双面投影烘焙 | **0** |
| **4d. 组装 & 粗对齐** | 无（本地 Blender） | **原样保留**：`tripo-project.mjs assemble` + `early.mjs place` | **0** |
| **5. Rigging** 自动绑骨 | **Tripo MCP `tripo_rig_model`**（`20` 积分） | **`scripts/local_autorig_from_donor.py`**（拟合本机 `clean_core` 53 骨，`17/17` 必需人形骨已通过 `rig-review.mjs` 校验）；或免费 AccuRIG / Mixamo / Tripo 网页免费绑骨 | **0** |
| **5b. 权重 + 物理 + 确认 VRM** | 无（本地 Blender） | **原样保留**：`rig.mjs weights` + `avatar-spring-setup` + `rig.mjs finish` | **0** |
| **6. Expressions** 表情/口型/视线 | 无（本地 Blender） | **原样保留** | **0** |
| **7. Test & Export VRM 1.0** | 无（本地 Blender） | **原样保留** | **0** |
| **总计（Tripo 付费积分）** | `460 ～ 500`（含返工 `500 ～ 700`） | **0 积分 / 无需 Pro 会员** | **0** |

> **灵活混用原则**：如果你某个 Tripo 网页账号当天有免费额度（比如白模或绑骨），完全可以把那一步换成网页端导出 FBX，其余被会员锁死或不想花钱的步骤用下面 3 个本地脚本补齐！

---

## 二、3 个本地平替脚本（已通过 Blender 5.3.1 冒烟测试）

脚本位置（`SKILL_DIR` 默认为 `C:\Users\lenovo\.gemini\config\skills\charakuru-custom-workflow`，其他 Agent 目录有完全一致的副本）：
- `SKILL_DIR\scripts\local_convert_split.py`
- `SKILL_DIR\scripts\local_uv_texture.py`
- `SKILL_DIR\scripts\local_autorig_from_donor.py`

> 所有命令中的 `$BLENDER` = `E:\steam\steamapps\common\Blender\blender.exe`；`tripo-project.mjs` / `rig.mjs` 必须在 **`D:\charakuru`** 目录执行。

### 步骤 3：转换头/体白模（替代 `tripo_multiview_to_model`）

把从混元 3D 网页端（`raw_head.glb` / `raw_body.glb`）或 Tripo 网页免费号导出的模型放进 `<CHAR>\work\local\`：

```powershell
$BLENDER = "E:\steam\steamapps\common\Blender\blender.exe"
$SC = "C:\Users\lenovo\.gemini\config\skills\charakuru-custom-workflow\scripts"
$L = "<CHAR>\work\local"
New-Item -ItemType Directory -Force -Path $L | Out-Null

# 1. 推荐：焊接 UV 缝 + 原生 Decimate 至 20,000 三角面（保持 1 块完整水密连通域，实测最接近原画 4K 贴图！）
& $BLENDER --background --factory-startup --disable-autoexec --python-exit-code 1 `
  --python "$SC\local_convert_split.py" -- convert "$L\raw_head.glb" "$L\head.fbx" --weld 0.0001 --decimate-tris 20000
& $BLENDER --background --factory-startup --disable-autoexec --python-exit-code 1 `
  --python "$SC\local_convert_split.py" -- convert "$L\raw_body.glb" "$L\body.fbx" --weld 0.0001 --decimate-tris 20000

# （若输入已是 Tripo 网页导出的低模 FBX，去掉 --decimate-tris 即可；朝向差 90° 可加 --rz -90）
```

写 `$L\candidates.json` 并导入 Charakuru：

```json
{
  "action": "candidates",
  "candidates": [
    { "source": "head", "fbx": "head.fbx", "orientation": [0, 0, 0] },
    { "source": "body", "fbx": "body.fbx", "orientation": [0, 0, 0] }
  ]
}
```

```powershell
Set-Location "D:\charakuru"
node scripts/tripo-project.mjs <CHAR> "$L\candidates.json"
```

*(回到工作台「Mesh check」确认头/体白模并点选定。)*

### 步骤 4a：本地部件分割（替代 `tripo_segment_model`）

```powershell
# glTF/混元导出的模型务必加 --weld 0.0001 焊接 UV 缝，否则会被拆成数百个单面碎片！
& $BLENDER --background --factory-startup --disable-autoexec --python-exit-code 1 `
  --python "$SC\local_convert_split.py" -- split "$L\raw_head.glb" "$L\head-seg.fbx" --weld 0.0001 --report "$L\head-split.json"
& $BLENDER --background --factory-startup --disable-autoexec --python-exit-code 1 `
  --python "$SC\local_convert_split.py" -- split "$L\raw_body.glb" "$L\body-seg.fbx" --weld 0.0001 --report "$L\body-split.json"
```

如果报告里 `parts` 只有 `1`（整块网格粘连），在 Blender 打开手动按面选择拆出 `hair` / `bangs` / `face` / `skirt` / `accessories` 后覆盖导出 FBX，再注册：

```json
{
  "action": "segmented",
  "segmented": [
    { "source": "head", "fbx": "head-seg.fbx", "orientation": [0, 0, 0] },
    { "source": "body", "fbx": "body-seg.fbx", "orientation": [0, 0, 0] }
  ]
}
```

```powershell
Set-Location "D:\charakuru"
node scripts/tripo-project.mjs <CHAR> "$L\segmented.json"
node scripts/tripo-project.mjs <CHAR> analyze
node scripts/tripo-project.mjs <CHAR> overview
# 目视 work/overview/*.png 写 classify.json（重点检查刘海/鬓角独立成组加入 springGroups）
node scripts/tripo-project.mjs <CHAR> "<CHAR>\work\classify.json"
node scripts/tripo-project.mjs <CHAR> prepare
```

### 步骤 4b + 4c：本地 Smart UV + 贴图（替代 Pro 限定 `tripo_uv_unwrap` + `tripo_texture_model`）

`prepare` 会导出各分组 FBX（如 `hair.fbx`、`head.fbx`、`upper_body.fbx`、`lower_body.fbx`、`accessories.fbx`）。逐组运行 `local_uv_texture.py`（**已验证顶点/面数 100% 不变、PNG 内嵌打包进 FBX**）：

```powershell
# 模式 A（推荐：配合混元 3D 开启纹理生成的 raw_*.glb 做 Cycles Bake）
& $BLENDER --background --factory-startup --disable-autoexec --python-exit-code 1 `
  --python "$SC\local_uv_texture.py" -- bake `
  --target "<prepared_hair.fbx>" --source "$L\raw_head.glb" `
  --out "$L\hair-ret.fbx" --tex-size 2048 --ray-dist 0.03

# 模式 B（配合无纹理白模 + Charakuru 前后见本图做正交双面投影烘焙）
& $BLENDER --background --factory-startup --disable-autoexec --python-exit-code 1 `
  --python "$SC\local_uv_texture.py" -- project `
  --target "<prepared_lower_body.fbx>" --front "<front.png>" --back "<back.png>" `
  --out "$L\lower-body-ret.fbx" --tex-size 2048
```

写 `$L\returns.json` 并一键组装回 Charakuru：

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

```powershell
Set-Location "D:\charakuru"
node scripts/tripo-project.mjs <CHAR> "$L\returns.json"
node scripts/tripo-project.mjs <CHAR> assemble
node scripts/early.mjs place <CHAR>
```

> 贴图清晰度建议先用 `--tex-size 2048` 试跑（快且稳）；定稿需要更高清晰度时改 `--tex-size 4096`。`--ray-dist` 建议控制在 `0.02–0.04`，防止悬空刘海烘到眼球上。

### 步骤 5：本地自动绑骨（替代 `tripo_rig_model`）

```powershell
Set-Location "D:\charakuru"
node scripts/rig.mjs export <CHAR>   # 生成 <CHAR>\work\rig\head-body.fbx

# 使用本机离线 clean_core 参考骨架（仅读取骨骼布局，绝不导出供体网格；男性角色改用 male\male.blend）
& $BLENDER --background --factory-startup --disable-autoexec --python-exit-code 1 `
  --python "$SC\local_autorig_from_donor.py" -- `
  --target "<CHAR>\work\rig\head-body.fbx" `
  --donor "D:\anime-character-studio\assets\clean_core\female\female.blend" `
  --out "$L\rig-local.fbx"

# 导入骨骼布局（已实测匹配 53 骨 / 必需人形骨 17/17）→ 继续走 Charakuru 原版权重转移 + 物理骨 + VRM 导出
node scripts/rig.mjs bones <CHAR> --fbx "$L\rig-local.fbx" --orientation 0,0,0
node scripts/rig.mjs weights <CHAR>
# 按 D:\charakuru\skills\avatar-spring-setup\SKILL.md 设置摆动骨骼（重点确认刘海！）
node scripts/rig.mjs finish <CHAR>
```

> **提示**：对于 Q 版大头或非标准体型角色，若 `rig-local.fbx` 关节拟合略有偏差，可在 Blender 打开 `rig-local.fbx` 微调肘/膝/肩/胯位置，或改用免费 **AccuRIG / Mixamo / Tripo 网页免费绑骨** 导出 FBX 后同样走 `node scripts/rig.mjs bones <CHAR> --fbx ... --orientation 0,0,0`。

---

## 三、真实角色 `Anis_lida` 实测对比结论（Blender 5.3.1）

| 指标 / 环节 | 混元 3D 原始高模 (`head_raw.glb`) | Instant Meshes (`head_quad_baked.glb`) | **Blender `Decimate` 20k + `Smart UV` + Cycles 2K Bake** |
| --- | --- | --- | --- |
| 顶点数 / 面数 | `364,864` / `496,524` 三角面 | `48,624` / `25,836` 三角面（`.blend` 原 `12,918` 四边面） | **`9,586` / `19,999` 三角面** |
| 焊接后连通域数 | **`1`**（水密整块） | **`771` 个碎块**（`7,368` 条边界边） | **`1`**（完整水密！） |
| 烘焙视觉效果 | 原生 3 张 4K，完美 | ❌ **破洞斑驳、眼球严重缺失**（碎块漏背） | ✅ **肉眼接近原画 4K，眼/睫毛/刘海/呆毛全保留** |
| Smart UV 耗时 | — | 慢且 UV 极碎 | **`16.9` 秒**（`--ray-dist 0.015 --cage 0.004`） |
| AI 语义分割 | ❌ 头/发/脸粘成 `1` 块 | ❌ 仍是碎块无法语义归类 | ❌ 需手工切分，或单独分件生成/走 Tripo 语义分割 |
| 骨骼适配 | — | — | `local_autorig_from_donor.py` 实测 **`53` 骨 / `17/17` 必需人形骨** |

> **关键教训**：对混元 3D 带薄发片的动漫角色，**常规保颜值默认用 `--weld 0.0001 --decimate-tris 20000` 保持单块水密再做 Smart UV + 紧射线 Cycles 烘焙**；**明确需要纯四边面布线时，按 `references/mesh-and-retopo-adapters.md` 执行「先 `Merge by Distance (1e-4)` 焊接 → `Instant Meshes` → 紧射线 2K Bake（`--ray-dist 0.015 --cage 0.004`）」**。
> **唯一不能全自动平替的短板**：**AI 语义部件分割（`tripo_segment_model`）**——因为混元直出 `raw` 是整块拓扑，`Separate by Loose Parts` 拆不开头发/脸/裙子；需要可摇摆刘海/裙摆时，要么手工在 Blender 切面，要么从源头把头发/本体/大饰品分开生成，要么单独把这一步交给 Tripo 付费/试用语义分割。
