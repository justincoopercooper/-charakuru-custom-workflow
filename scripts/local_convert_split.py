"""Local free replacement for Tripo Web/MCP candidate conversion & segmentation.

Usage (Blender 5.2+):
  blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
    --python local_convert_split.py -- convert INPUT.(glb|gltf|fbx|obj) OUTPUT.fbx [--weld 0.0001] [--rx 0 --ry 0 --rz 0]
  blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
    --python local_convert_split.py -- split INPUT.(glb|gltf|fbx|obj) OUTPUT.fbx [--report OUT.json] [--min-faces 0]

Exports FBX matching Charakuru's exact axis convention (axis_forward='-Z', axis_up='Y',
orientation [0,0,0] when importing via tripo-project.mjs candidates/segmented).
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_model(path: Path):
    ext = path.suffix.lower()
    before = set(bpy.data.objects)
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(path))
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(path), use_image_search=False, use_anim=False)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=str(path))
    else:
        raise ValueError(f"Unsupported input format: {ext}")
    bpy.context.view_layer.update()
    added = set(bpy.data.objects) - before
    meshes = [o for o in added if o.type == "MESH"]
    if not meshes:
        raise ValueError(f"No mesh objects found in {path}")
    for o in meshes:
        world = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
        o.data.transform(world)
    for o in added - set(meshes):
        bpy.data.objects.remove(o, do_unlink=True)
    return meshes


def apply_rotation(meshes, rx, ry, rz):
    if rx == 0 and ry == 0 and rz == 0:
        return
    m = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix().to_4x4()
    for o in meshes:
        o.data.transform(m)


_VALID_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tga", ".tif", ".tiff"}
_FORMAT_TO_EXT = {
    "JPEG": ".jpg",
    "PNG": ".png",
    "WEBP": ".webp",
    "BMP": ".bmp",
    "TARGA": ".tga",
    "TARGA_RAW": ".tga",
    "TIFF": ".tif",
}


def _detect_image_ext(img) -> str:
    data = b""
    if img.packed_file is not None:
        data = bytes(img.packed_file.data[:16])
    elif img.filepath:
        fp = Path(bpy.path.abspath(img.filepath))
        if fp.is_file():
            with fp.open("rb") as f:
                data = f.read(16)
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    if data.startswith(b"BM"):
        return ".bmp"
    return _FORMAT_TO_EXT.get(getattr(img, "file_format", "").upper(), ".png")


def ensure_image_extensions():
    """Ensure every embedded/packed image has a valid extension for Three.js FBXLoader."""
    renamed = []
    for img in bpy.data.images:
        if img.type != "IMAGE" or img.name in ("Render Result", "Viewer Node"):
            continue
        raw_path = img.filepath or img.filepath_raw or img.name
        stem_path = Path(raw_path.replace("\\", "/"))
        cur_ext = stem_path.suffix.lower()
        name_ext = Path(img.name).suffix.lower()
        if cur_ext in _VALID_IMAGE_EXTS and name_ext in _VALID_IMAGE_EXTS:
            continue
        ext = _detect_image_ext(img)
        base = stem_path.stem if stem_path.stem else Path(img.name).stem
        new_filename = f"{base}{ext}"
        old_name = img.name
        if name_ext not in _VALID_IMAGE_EXTS:
            img.name = new_filename
        if cur_ext not in _VALID_IMAGE_EXTS:
            parent = str(stem_path.parent).replace("\\", "/")
            img.filepath = new_filename if parent in ("", ".") else f"{parent}/{new_filename}"
            img.filepath_raw = img.filepath
        renamed.append({"from": old_name, "to": img.name, "filepath": img.filepath})
    if renamed:
        print(json.dumps({"fixed_image_extensions": renamed}, ensure_ascii=False))


def export_fbx(meshes, out_path: Path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    ensure_image_extensions()
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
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


def weld_vertices(meshes, distance: float):
    if distance <= 0:
        return
    for o in meshes:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=distance)
        bm.to_mesh(o.data)
        bm.free()
        o.data.update()


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_conv = sub.add_parser("convert")
    p_conv.add_argument("input")
    p_conv.add_argument("output")
    p_conv.add_argument("--weld", type=float, default=0.0)
    p_conv.add_argument("--decimate-tris", type=int, default=0, help="Target triangle count (keeps 1 intact island; recommended 20000 for Hunyuan raw)")
    p_conv.add_argument("--rx", type=float, default=0.0)
    p_conv.add_argument("--ry", type=float, default=0.0)
    p_conv.add_argument("--rz", type=float, default=0.0)

    p_split = sub.add_parser("split")
    p_split.add_argument("input")
    p_split.add_argument("output")
    p_split.add_argument("--report", default="")
    p_split.add_argument("--weld", type=float, default=0.0)
    p_split.add_argument("--min-faces", type=int, default=0)
    p_split.add_argument("--rx", type=float, default=0.0)
    p_split.add_argument("--ry", type=float, default=0.0)
    p_split.add_argument("--rz", type=float, default=0.0)

    args = parser.parse_args(argv)
    clear_scene()
    in_path = Path(args.input).resolve()
    out_path = Path(args.output).resolve()
    meshes = import_model(in_path)
    apply_rotation(meshes, args.rx, args.ry, args.rz)

    if args.cmd == "convert":
        weld_vertices(meshes, args.weld)
        if args.decimate_tris > 0:
            for o in meshes:
                cur = len(o.data.polygons)
                if cur > args.decimate_tris:
                    mod = o.modifiers.new("Dec", "DECIMATE")
                    mod.ratio = float(args.decimate_tris) / float(cur)
                    bpy.ops.object.select_all(action="DESELECT")
                    o.select_set(True)
                    bpy.context.view_layer.objects.active = o
                    bpy.ops.object.modifier_apply(modifier="Dec")
        export_fbx(meshes, out_path)
        print(json.dumps({
            "action": "convert",
            "output": str(out_path),
            "meshes": len(meshes),
            "polys": sum(len(o.data.polygons) for o in meshes),
        }))
        return

    weld_vertices(meshes, args.weld)
    # split: separate loose parts while keeping coordinates/materials/UV intact
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.separate(type="LOOSE")
    bpy.ops.object.mode_set(mode="OBJECT")

    parts = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    kept = []
    dropped = 0
    min_faces = max(int(args.min_faces), 1)  # Always drop 0-face loose-edge/vertex junk (hangs FBX import)
    for o in parts:
        if len(o.data.polygons) < min_faces:
            bpy.data.objects.remove(o, do_unlink=True)
            dropped += 1
        else:
            kept.append(o)
    if not kept:
        raise ValueError("All parts were filtered out; lower --min-faces")

    export_fbx(kept, out_path)
    info = {
        "action": "split",
        "output": str(out_path),
        "parts": len(kept),
        "dropped": dropped,
        "faces": [len(o.data.polygons) for o in kept],
    }
    if args.report:
        Path(args.report).write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(json.dumps(info))


if __name__ == "__main__":
    main()
