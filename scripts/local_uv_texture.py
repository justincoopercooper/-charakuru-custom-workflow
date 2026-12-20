"""Local free replacement for Tripo Pro Smart UV + Texture (returns.json).

Strictly preserves vertex coordinates and polygon topology of the `prepare` group FBX
so Charakuru's `restore_uv` matches cleanly during `tripo-project.mjs assemble`.

Modes:
  bake    - Smart UV unwrap target group FBX, then Cycles-bake Base Color from a textured
            source GLB/FBX (e.g. Hunyuan 3D textured high-poly).
  project - Smart UV unwrap target group FBX, then smoothly blend orthographic front/back
            reference PNGs (from Charakuru's images/retexture references) onto the UVs.
  uv-only - Smart UV unwrap only (solid neutral color placeholder texture).

Usage (Blender 5.2+):
  blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
    --python local_uv_texture.py -- bake --target group.fbx --source raw.glb --out ret.fbx [--tex-size 2048] [--ray-dist 0.03]
  blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
    --python local_uv_texture.py -- project --target group.fbx --front f.png --back b.png --out ret.fbx [--tex-size 2048]
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_meshes(path: Path):
    ext = path.suffix.lower()
    before = set(bpy.data.objects)
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(path))
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(path), use_image_search=False, use_anim=False)
    else:
        raise ValueError(f"Unsupported format: {ext}")
    bpy.context.view_layer.update()
    added = set(bpy.data.objects) - before
    meshes = sorted((o for o in added if o.type == "MESH"), key=lambda o: o.name)
    if not meshes:
        raise ValueError(f"No meshes found in {path}")
    for o in meshes:
        world = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
        o.data.transform(world)
    for o in added - set(meshes):
        bpy.data.objects.remove(o, do_unlink=True)
    return meshes


def bbox(meshes):
    pts = [v.co for o in meshes for v in o.data.vertices]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def smart_uv_unwrap(obj, angle_deg=66.0, margin=0.004):
    mesh = obj.data
    while mesh.uv_layers:
        mesh.uv_layers.remove(mesh.uv_layers[0])
    uv = mesh.uv_layers.new(name="UVMap")
    mesh.uv_layers.active = uv
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(
        angle_limit=math.radians(angle_deg),
        island_margin=margin,
        area_weight=0.0,
        correct_aspect=True,
        scale_to_bounds=False,
    )
    try:
        bpy.ops.uv.pack_islands(rotate=True, margin=margin)
    except Exception:
        pass
    bpy.ops.object.mode_set(mode="OBJECT")
    mesh.update()


def make_output_material(name: str, tex_size: int, fill_rgba=(0.82, 0.82, 0.82, 1.0)):
    img = bpy.data.images.new(name=f"{name}_basecolor", width=tex_size, height=tex_size, alpha=False)
    arr = np.empty((tex_size, tex_size, 4), dtype=np.float32)
    arr[...] = fill_rgba
    img.pixels.foreach_set(arr.ravel())
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    for n in nt.nodes:
        n.select = False
    tex.select = True
    nt.nodes.active = tex
    return mat, img


def route_source_to_emit(source_objs):
    """Ensure Cycles EMIT bake reads the true Base Color texture without lighting bias."""
    seen = set()
    for o in source_objs:
        for slot in o.material_slots:
            mat = slot.material
            if not mat or mat.as_pointer() in seen or not mat.use_nodes:
                continue
            seen.add(mat.as_pointer())
            nt = mat.node_tree
            out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if not out or not bsdf:
                continue
            emit = nt.nodes.new("ShaderNodeEmission")
            bc = bsdf.inputs["Base Color"]
            if bc.is_linked:
                nt.links.new(bc.links[0].from_socket, emit.inputs["Color"])
            else:
                emit.inputs["Color"].default_value = bc.default_value
            nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])


def join_objects(objs, name):
    if len(objs) == 1:
        objs[0].name = name
        return objs[0]
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = name
    return joined


def project_front_back_to_image(target_obj, front_path: Path, back_path: Path, out_img, margin_px=12):
    """Rasterize orthographic front (-Y) / back (+Y) reference PNGs onto Smart UV pixels.

    Uses smooth per-pixel normal.y blend + simple dilation to fill UV seams cleanly.
    """
    tex_size = out_img.size[0]
    f_img = bpy.data.images.load(str(front_path))
    b_img = bpy.data.images.load(str(back_path))
    fw, fh = f_img.size
    bw, bh = b_img.size
    f_px = np.array(f_img.pixels[:], dtype=np.float32).reshape((fh, fw, 4))
    b_px = np.array(b_img.pixels[:], dtype=np.float32).reshape((bh, bw, 4))

    # Compute tight foreground bounding box from alpha or non-white background
    def content_bounds(px):
        rgb = px[..., :3]
        alpha = px[..., 3]
        if float(alpha.min()) < 0.95:
            mask = alpha > 0.1
        else:
            bg = px[0, 0, :3]
            mask = np.linalg.norm(rgb - bg, axis=-1) > 0.04
        ys, xs = np.where(mask)
        if len(xs) == 0:
            return 0, px.shape[1] - 1, 0, px.shape[0] - 1
        return int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())

    fx0, fx1, fy0, fy1 = content_bounds(f_px)
    bx0, bx1, by0, by1 = content_bounds(b_px)

    mesh = target_obj.data
    lo, hi = bbox([target_obj])
    span = hi - lo
    sx = max(span.x, 1e-6)
    sz = max(span.z, 1e-6)
    uv_data = mesh.uv_layers.active.data
    canvas = np.zeros((tex_size, tex_size, 4), dtype=np.float32)
    mask = np.zeros((tex_size, tex_size), dtype=bool)

    mesh.calc_loop_triangles()

    def sample(px, x0, x1, y0, y1, u, v):
        ix = int(np.clip(round(x0 + u * (x1 - x0)), 0, px.shape[1] - 1))
        iy = int(np.clip(round(y0 + v * (y1 - y0)), 0, px.shape[0] - 1))
        return px[iy, ix, :3]

    for tri in mesh.loop_triangles:
        li = tri.loops
        vi = tri.vertices
        uvs = np.array([uv_data[i].uv[:] for i in li], dtype=np.float32) * (tex_size - 1)
        pts = np.array([mesh.vertices[i].co[:] for i in vi], dtype=np.float32)
        nrm = tri.normal

        umin = max(0, int(math.floor(uvs[:, 0].min())))
        umax = min(tex_size - 1, int(math.ceil(uvs[:, 0].max())))
        vmin = max(0, int(math.floor(uvs[:, 1].min())))
        vmax = min(tex_size - 1, int(math.ceil(uvs[:, 1].max())))
        if umin > umax or vmin > vmax:
            continue

        x0, y0 = uvs[0]
        x1, y1 = uvs[1]
        x2, y2 = uvs[2]
        denom = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(denom) < 1e-8:
            continue

        # Front faces -Y in Charakuru axes; back faces +Y (mirrored horizontally on screen)
        w_back = float(np.clip((nrm.y + 0.15) / 0.30, 0.0, 1.0))
        w_front = 1.0 - w_back

        for py in range(vmin, vmax + 1):
            for px_i in range(umin, umax + 1):
                w0 = ((y1 - y2) * (px_i - x2) + (x2 - x1) * (py - y2)) / denom
                w1 = ((y2 - y0) * (px_i - x2) + (x0 - x2) * (py - y2)) / denom
                w2 = 1.0 - w0 - w1
                if w0 < -1e-4 or w1 < -1e-4 or w2 < -1e-4:
                    continue
                pos = w0 * pts[0] + w1 * pts[1] + w2 * pts[2]
                nx = (pos[0] - lo.x) / sx
                nz = (pos[2] - lo.z) / sz
                cf = sample(f_px, fx0, fx1, fy0, fy1, nx, nz)
                cb = sample(b_px, bx0, bx1, by0, by1, 1.0 - nx, nz)
                canvas[py, px_i, :3] = w_front * cf + w_back * cb
                canvas[py, px_i, 3] = 1.0
                mask[py, px_i] = True

    # Simple UV gutter dilation to prevent black seams
    for _ in range(margin_px):
        unfilled = ~mask
        if not np.any(unfilled):
            break
        acc = np.zeros_like(canvas[..., :3])
        cnt = np.zeros((tex_size, tex_size), dtype=np.float32)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            sm = np.roll(np.roll(mask, dy, axis=0), dx, axis=1)
            sr = np.roll(np.roll(canvas[..., :3], dy, axis=0), dx, axis=1)
            valid = unfilled & sm
            acc[valid] += sr[valid]
            cnt[valid] += 1.0
        fill = cnt > 0
        canvas[fill, :3] = acc[fill] / cnt[fill, None]
        canvas[fill, 3] = 1.0
        mask |= fill

    out_img.pixels.foreach_set(canvas.ravel())
    bpy.data.images.remove(f_img)
    bpy.data.images.remove(b_img)


def save_and_pack_image(img, png_path: Path):
    png_path.parent.mkdir(parents=True, exist_ok=True)
    img.filepath_raw = str(png_path)
    img.file_format = "PNG"
    img.save()
    img.pack()
    img.filepath_raw = "//" + png_path.name


def export_fbx(obj, out_path: Path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(
        filepath=str(out_path),
        use_selection=True,
        object_types={"MESH"},
        use_mesh_modifiers=False,
        bake_anim=False,
        add_leaf_bones=False,
        path_mode="COPY",
        embed_textures=True,
        axis_forward="-Z",
        axis_up="Y",
        bake_space_transform=True,
        apply_scale_options="FBX_SCALE_ALL",
    )


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=("bake", "project", "uv-only"))
    p.add_argument("--target", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--source", default="")
    p.add_argument("--front", default="")
    p.add_argument("--back", default="")
    p.add_argument("--tex-size", type=int, default=2048)
    p.add_argument("--ray-dist", type=float, default=0.015)
    p.add_argument("--cage", type=float, default=0.004)
    p.add_argument("--margin", type=int, default=12)
    args = p.parse_args(argv)

    clear_scene()
    target_path = Path(args.target).resolve()
    out_path = Path(args.out).resolve()
    stem = out_path.stem
    png_path = out_path.with_name(f"{stem}_basecolor.png")

    targets = import_meshes(target_path)
    target = join_objects(targets, stem)
    # Record vertex count before UV unwrap to guarantee exact geometry preservation
    orig_verts = len(target.data.vertices)
    orig_polys = len(target.data.polygons)

    smart_uv_unwrap(target)
    mat, img = make_output_material(stem, args.tex_size)
    target.data.materials.clear()
    target.data.materials.append(mat)
    for poly in target.data.polygons:
        poly.material_index = 0

    if args.mode == "bake":
        if not args.source:
            raise ValueError("--source is required for bake mode")
        sources = import_meshes(Path(args.source).resolve())
        route_source_to_emit(sources)
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = 1
        scene.render.bake.margin = args.margin
        scene.render.bake.use_selected_to_active = True
        scene.render.bake.cage_extrusion = args.cage
        scene.render.bake.max_ray_distance = args.ray_dist
        bpy.ops.object.select_all(action="DESELECT")
        for s in sources:
            s.select_set(True)
        target.select_set(True)
        bpy.context.view_layer.objects.active = target
        bpy.ops.object.bake(type="EMIT")
        for s in sources:
            bpy.data.objects.remove(s, do_unlink=True)
    elif args.mode == "project":
        if not args.front or not args.back:
            raise ValueError("--front and --back are required for project mode")
        project_front_back_to_image(target, Path(args.front).resolve(), Path(args.back).resolve(), img, args.margin)

    assert len(target.data.vertices) == orig_verts and len(target.data.polygons) == orig_polys, "Geometry changed!"
    save_and_pack_image(img, png_path)
    export_fbx(target, out_path)
    print(json.dumps({
        "mode": args.mode,
        "output": str(out_path),
        "texture": str(png_path),
        "vertices": orig_verts,
        "polygons": orig_polys,
        "tex_size": args.tex_size,
    }))


if __name__ == "__main__":
    main()
