"""Inspect a 3D model (GLB/GLTF/FBX/OBJ) before Step 3/4 in Charakuru custom workflow.

Reports:
  - vertex/polygon/quad/triangle counts
  - welded loose-island count (at dist=1e-4)
  - non-manifold (>2 faces/edge) and boundary (1 face/edge) edge counts
  - embedded/linked texture dimensions
  - recommended Charakuru custom workflow route (Decimate vs pre-segmented vs bake/project)

Usage (Blender 5.2+):
  blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
    --python inspect_topology.py -- INPUT.(glb|gltf|fbx|obj) [--out REPORT.json]
"""
import argparse
import json
import sys
from pathlib import Path

import bmesh
import bpy


def import_model(path: Path):
    ext = path.suffix.lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(path))
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(path), use_image_search=False, use_anim=False)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=str(path))
    else:
        raise ValueError(f"Unsupported format: {ext}")
    return [o for o in bpy.data.objects if o.type == "MESH"]


def inspect(path: Path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    meshes = import_model(path)
    if not meshes:
        raise ValueError(f"No meshes in {path}")

    verts = sum(len(o.data.vertices) for o in meshes)
    polys = sum(len(o.data.polygons) for o in meshes)
    quads = sum(sum(1 for f in o.data.polygons if len(f.vertices) == 4) for o in meshes)
    tris = sum(sum(1 for f in o.data.polygons if len(f.vertices) == 3) for o in meshes)

    bm = bmesh.new()
    for o in meshes:
        bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    visited = set()
    islands = []
    for f in bm.faces:
        if f.index in visited:
            continue
        stack = [f]
        visited.add(f.index)
        count = 0
        while stack:
            cur = stack.pop()
            count += 1
            for e in cur.edges:
                for lf in e.link_faces:
                    if lf.index not in visited:
                        visited.add(lf.index)
                        stack.append(lf)
        islands.append(count)
    islands.sort(reverse=True)
    nonman_gt2 = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    boundary = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    bm.free()

    textures = [
        {"name": im.name, "size": list(im.size)}
        for im in bpy.data.images
        if im.size[0] > 0 and im.size[1] > 0
    ]
    has_textures = len(textures) > 0
    island_count = len(islands)

    # Evidence-based routing recommendations (verified on Anis_lida)
    recs = {
        "step3_retopo": (
            "use local_convert_split.py convert --weld 0.0001 --decimate-tris 20000 (keeps 1 intact island)"
            if polys > 40000
            else "keep original face count (no decimate needed)"
        ),
        "step3_quad_warning": (
            "model has non-manifold/open edges; do NOT feed straight into ReQuad/QuadWild (failed in 179.6s on Anis_lida). "
            "Use Decimate 20k, or welded Instant Meshes if quads are strictly required."
            if (nonman_gt2 > 0 or boundary > 0)
            else "clean 2-manifold mesh; eligible for ReQuad/QuadWild if quads are desired"
        ),
        "step4_split": (
            "already multi-part; proceed with local_convert_split.py split --weld 0.0001 -> analyze -> overview"
            if island_count > 1
            else "single fused island (cannot auto-split by loose parts); split manually in Blender, generate detachable props separately, or use Tripo segmentation only for this mesh"
        ),
        "step4_texture": (
            "use local_uv_texture.py bake --target <prepared.fbx> --source <this_raw_file> --ray-dist 0.015 --cage 0.004"
            if has_textures
            else "no embedded textures; use local_uv_texture.py project --front/--back or Tripo Web texturing"
        ),
    }

    return {
        "file": str(path),
        "objects": len(meshes),
        "verts": verts,
        "polys": polys,
        "quad_ratio": round(quads / max(polys, 1), 4),
        "tri_ratio": round(tris / max(polys, 1), 4),
        "islands_welded": island_count,
        "top5_islands": islands[:5],
        "nonmanifold_edges_gt2": nonman_gt2,
        "boundary_edges": boundary,
        "textures": textures,
        "has_textures": has_textures,
        "recommendations": recs,
    }


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("input")
    p.add_argument("--out", default="")
    args = p.parse_args(argv)
    report = inspect(Path(args.input).resolve())
    text = json.dumps(report, indent=2, ensure_ascii=False)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
