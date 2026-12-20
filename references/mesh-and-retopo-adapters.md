# Step 3 / 3.5 模型来源与重拓扑适配器（含 `Anis_lida` 实测数据）

本文件固化本机 Charakuru 定制工作流在 **Step 3（初始 3D 生成）** 与 **Step 3.5（减面 / 重拓扑）** 的默认策略与真实基准结果。

## 一、默认生成策略（用户已确认）

1. **主路线：混元 3D（`3d.hunyuan.tencent.com`，开启纹理生成直出 GLB）**
   - 优先让混元 3D 承担**头部（带完整头发与五官）**与**身体（T-pose 带服装）**，保住脸型和 4K 眼神/服饰贴图；
   - **可拆卸独立小件**（武器、发夹、大蝴蝶结、头冠等）：在 Step 2 **单独出图并单独生成/直接建模**，不要与头/体粘在一起。
2. **可选路线：Tripo 网页版 / Tripo MCP**
   - 仅在某个模型**确实需要 AI 语义自动拆件或四边面布线、且本地平替达不到要求**时按需切换；
   - 支持头/体混搭（例如头用混元 3D 保颜值，体用 Tripo 网页版方便拆件），导入 Charakuru 时**网页/混元/本地 FBX 一律 `orientation/rotation: [0,0,0]`**，只有 Tripo MCP 才用 `[0,0,-90]`。

## 二、入库前必跑体检脚本：`inspect_topology.py`

每个原始 `head` / `body` 拿到手后，先跑一次体检，根据真实数据走对应分支（**绝不盲目喂给重拓扑工具**）：

```powershell
$BLENDER = "E:\steam\steamapps\common\Blender\blender.exe"
$SC = "C:\Users\lenovo\.gemini\config\skills\charakuru-custom-workflow\scripts"

& $BLENDER --background --factory-startup --disable-autoexec --python-exit-code 1 `
  --python "$SC\inspect_topology.py" -- "<raw_model.glb_or_fbx>" --out "<report.json>"
```

根据输出 JSON 的 `recommendations` 分流：
- `has_textures == true` → Step 4c 锁定 `local_uv_texture.py bake`（并保存该原高模作为烘焙源）；`false` → 走 `project` 或 Tripo 网页贴图。
- `islands_welded > 1` → 可直接进 `local_convert_split.py split --weld 0.0001` + `analyze` + `overview`；`== 1` → 提示为整块融合模型（手工切面 / 小件源头分建 / 或仅分割这一步走 Tripo）。
- `nonmanifold_edges_gt2 > 0` 或 `boundary_edges > 0` → **不要直接喂给 ReQuad/QuadWild**；默认走 `Decimate 20k`。

## 三、真实基准：`Anis_lida\raw\head_raw.glb` 横向对比（Blender 5.3.1）

| 方案 | 顶点数 / 面数 | 四边面率 | 焊接后岛数 | 非流形 / 边界边 | 耗时 | 真实视觉/运行结果 |
| --- | --- | --- | --- | --- | --- | --- |
| **混元 3D 原始高模** | `364,864` / `496,524` 三角 | `0.0%` | `1` | `74` / `156` | — | 3 张 `4096×4096`，基准满分 |
| **Blender `Decimate` 20k + Tight 2K Bake**（**当前默认推荐**） | **`9,586` / `19,999` 三角** | `0.0%` | **`1`**（水密完整） | — | **`16.9s`** | ✅ **眼睛零串色、睫毛/呆毛锐利，肉眼最接近 4K 原高模** |
| **未焊接 `Instant Meshes`**（旧版 `3d-jianmo`） | `48,624` / `25,836` 三角（原 `.blend` `12,918` 四边） | `100%`（`.blend`） | **`679` 碎块** | `0` / **`7,368`** | — | ❌ **严重破洞、眼球缺失**（未焊接 UV 缝导致） |
| **焊接后 `Instant Meshes`**（`3d-jianmo` `joined/head.glb`） | `19,250` / `18,970` 四边 | **`100%`** | `12` | `0` / `690` | — | ⚠️ 完整无破洞，但需收紧烘焙 `--ray-dist 0.015 --cage 0.004` 防刘海串到眼球 |
| **`ReQuad v0.11.3`（QuadWild bi-MDF）直喂 80k 预处理网格** | `39,588` / `80,000`（输入） | — | `1` | **`74` / `137`** | **`179.6s` 失败** | ❌ **`QUADWILD` 引擎报错取消（`CANCELLED`）**——非流形/开口边导致求解失败 |

## 四、选型结论与阶段红线

1. **默认走 Blender `Decimate` 20k**（`local_convert_split.py convert --weld 0.0001 --decimate-tris 20000`）：快、稳、单块水密、视觉还原度实测最高。
2. **明确需要纯四边面布线时**（如后续进 Blender 精细雕脸做 ARKit 52）：优先用 **焊接后 `Instant Meshes`** + 紧射线 2K 烘焙（`--ray-dist 0.015 --cage 0.004`）；只有在确保输入是严格水密 2-流形时才考虑 `ReQuad`。
3. **重拓扑红线**：**所有减面/重拓扑只能发生在 Step 3（`candidates` 导入前）**，Step 4 `prepare` 导出分组后绝不改变顶点或面拓扑，否则 Charakuru `assemble` 无法回贴 UV。
