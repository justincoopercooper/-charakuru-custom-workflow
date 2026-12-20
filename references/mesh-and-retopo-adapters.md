# Step 3 / 3.5 模型来源与重拓扑适配器（含 `Anis_lida` 全部实测数据）

本文件固化本机 Charakuru 定制工作流在 **Step 3（初始 3D 生成）** 与 **Step 3.5（减面 / 四边面重拓扑）** 的**仅保留实测有效**的路线。

## 一、默认生成策略

1. **主路线：混元 3D（`3d.hunyuan.tencent.com`，开启纹理生成直出 GLB）**
   - 优先让混元 3D 承担**头部（带完整头发与五官）**与**身体（T-pose 带服装）**，保住脸型和 4K 眼神/服饰贴图；
   - **可拆卸独立小件**（武器、发夹、大蝴蝶结、头冠等）：在 Step 2 **单独出图并单独生成/直接建模**，不要与头/体粘在一起。
2. **可选路线：Tripo 网页版 / Tripo MCP**
   - 仅在某个模型**确实需要 AI 语义自动拆件、且本地平替达不到要求**时按需切换；
   - 支持头/体混搭，导入 Charakuru 时**网页/混元/本地 FBX 一律 `orientation/rotation: [0,0,0]`**，只有 Tripo MCP 才用 `[0,0,-90]`。

## 二、入库前必跑体检脚本：`inspect_topology.py`

```powershell
$BLENDER = "E:\steam\steamapps\common\Blender\blender.exe"
$SC = "C:\Users\lenovo\.gemini\config\skills\charakuru-custom-workflow\scripts"

& $BLENDER --background --factory-startup --disable-autoexec --python-exit-code 1 `
  --python "$SC\inspect_topology.py" -- "<raw_model.glb_or_fbx>" --out "<report.json>"
```

根据输出 JSON 分流：
- `has_textures == true` → Step 4c 走 `local_uv_texture.py bake`（并保留该原高模作烘焙源）；`false` → 走 `project` 或 Tripo 网页贴图。
- `islands_welded > 1` → 可直接进 `local_convert_split.py split --weld 0.0001` + `analyze` + `overview`；`== 1` → 为整块融合模型（手工切面 / 小件源头分建 / 或仅分割这一步走 Tripo）。

## 三、两条实测有效的重拓扑方案

### 方案 1（保颜值默认首选）：焊接 + Blender `Decimate` 20k + 紧射线 2K Bake

- **适合**：Charakuru 免费平替工作流常规出模，追求最快、最稳、双眼零串色、最接近原 4K 贴图。
- 命令见 `references/local-free-pipeline.md`（`local_convert_split.py convert --weld 0.0001 --decimate-tris 20000` + `local_uv_texture.py bake --ray-dist 0.015 --cage 0.004`）。

### 方案 2（纯四边面唯一实测有效方案）：先焊接 `Merge by Distance` → `Instant Meshes` → 紧射线 2K Bake

- **适合**：明确需要 **纯四边面布线（`quad_ratio = 1.0`）**，例如后续进 Blender 雕脸、做口齿与 ARKit 52 表情。
- **核心前提**：**导出给 `Instant Meshes` 之前必须先在 Blender 执行 `Merge by Distance (dist=1e-4)` 焊接 UV 缝顶点**（否则会像旧版脚本一样炸成 `679` 个碎块导致破洞丢眼！）。
- **已验证操作步骤**：

```powershell
$BLENDER = "E:\steam\steamapps\common\Blender\blender.exe"
$IM = "D:\yuri-tools\apps\instant-meshes\Instant Meshes.exe"
$SC = "C:\Users\lenovo\.gemini\config\skills\charakuru-custom-workflow\scripts"
$L = "<CHAR>\work\local"

# 1. 焊接 UV 缝顶点并导出干净 OBJ（禁止直接用未焊接 GLB 导出 OBJ！）
& $BLENDER --background --factory-startup --disable-autoexec --python-exit-code 1 --python-expr @"
import bpy, bmesh
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r'$L\raw_head.glb')
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
bpy.ops.object.select_all(action='DESELECT')
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1: bpy.ops.object.join()
obj = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bm = bmesh.new(); bm.from_mesh(obj.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
bm.to_mesh(obj.data); bm.free(); obj.data.update()
bpy.ops.wm.obj_export(filepath=r'$L\head_welded.obj', export_materials=False, export_uv=False, export_normals=True)
"@

# 2. 用 Instant Meshes 生成纯四边面（头部建议 15000–20000，身体建议 25000–35000）
& $IM "$L\head_welded.obj" -o "$L\head_quad.obj" -f 18000 -D

# 3. OBJ 转 FBX，再用 tight Cycles 2K 烘焙回贴混元原 4K 贴图（防止刘海串色到眼球！）
& $BLENDER --background --factory-startup --disable-autoexec --python-exit-code 1 `
  --python "$SC\local_convert_split.py" -- convert "$L\head_quad.obj" "$L\head.fbx"
& $BLENDER --background --factory-startup --disable-autoexec --python-exit-code 1 `
  --python "$SC\local_uv_texture.py" -- bake --target "$L\head.fbx" --source "$L\raw_head.glb" `
  --out "$L\head_quad_baked.fbx" --tex-size 2048 --ray-dist 0.015 --cage 0.004
```

*(注：如需直接走 `/3d-jianmo` 全套 Lida-V 精修，也可参考 `D:\3d-jianmo\workspace\Anis_lida\mesh\joined\` 的已验证参数。)*

## 四、`Anis_lida` 真实模型全部实测对比（Blender 5.3.1）

| 测试项 | 输入 / 方案 | 实测数据与耗时 | 结果 |
| --- | --- | --- | --- |
| **头部原高模基准** | `raw\head_raw.glb` | `364,864` 顶点 / `496,524` 三角、`1` 岛、`74` 非流形 / `156` 边界、3 张 `4096×4096` | 基准满分 |
| **头部 `Decimate 20k` + 紧射线 2K Bake** | `local_convert_split.py` + `local_uv_texture.py` | **`9,586` 顶点 / `19,999` 三角、`1` 块水密、`16.9s`** | ✅ **双眼零串色、睫毛/呆毛锐利** |
| **全身 `Decimate 20k` + 紧射线 2K Bake** | `body_raw.glb`（`499,552` 三角） | **`9,846` 顶点 / `19,999` 三角、`30.1s`**、`production.py measure` 通过 | ✅ **肉眼几乎与 4K 原高模一致** |
| **头部 `project` 双面正交投影** | `head_dec.fbx` + 前后透明图 | `9,586` 顶点 / `19,998` 面、`9.8s` | ✅ 正/背面干净，侧面耳际有轻微过渡 |
| **头部焊接后 `Instant Meshes`** | `mesh\joined\head.glb` | **`19,250` 顶点 / `18,970` 纯四边面（`100%`）、`12` 块、`690` 边界** | ✅ **唯一实测可用的纯四边面方案**（烘焙需收紧射线防刘海串色） |
| **全身本地 `clean_core` 骨骼拟合** | `body_dec.fbx` + `clean_core\female.blend` | Charakuru `rig-review.mjs` 返回 **`{"bones":53,"requiredBones":"17/17"}`** | ✅ 通过 |
| **未焊接 `Instant Meshes`** | 旧 `mesh\head_quad_baked.glb` | `679` 碎块 / `7,368` 边界边 | ❌ **已弃用**（碎块破洞丢眼） |
| **Blender 内置 `QuadriFlow`** | `head_raw.glb` 预减面 `60k` | `9.9s`，`74` 非流形 / `137` 边界边 | ❌ **已实测排除**（报错 `CANCELLED`，要求严格流形一致法线） |
| **`ReQuad v0.11.3`（QuadWild）** | `head_raw.glb` 预减面 `80k` | `179.6s`，`74` 非流形 / `137` 边界边 | ❌ **已实测排除**（引擎报错 `CANCELLED`） |
| **松散连通域自动拆件** | `head_raw.glb` + `body_raw.glb` | 焊接后均为 `islands_welded: 1` | ❌ **不能自动平替 Tripo AI 语义分割** |

## 五、阶段红线

- **所有减面/四边面重拓扑只能做在 Step 3（`candidates` 导入前）**；Step 4 `prepare` 导出分组后绝不改顶点或面拓扑，否则 Charakuru `assemble` 无法回贴 UV。
