"""Local zero-credit replacement for Tripo MCP `tripo_rig_model` (`rig.mjs bones`).

Fits ONLY the humanoid bone hierarchy (17+ bones) from a local reference armature
(e.g. D:/anime-character-studio/assets/clean_core/female/female.blend) onto Charakuru's
exported head-body.fbx bounding box, exports a rigged FBX with dummy weights (because
`rig.mjs bones` reads ONLY bone layout; `rig.mjs weights` handles real skinning!).

Note: Donor mesh is NEVER exported or copied — only the bone layout is used offline.

Usage (Blender 5.2+):
  blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
    --python local_autorig_from_donor.py -- --target head-body.fbx --donor female.blend --out rig-local.fbx
"""
import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


REQUIRED_17 = (
    "hips", "spine", "chest", "neck", "head",
    "leftUpperArm", "leftLowerArm", "leftHand",
    "rightUpperArm", "rightLowerArm", "rightHand",
    "leftUpperLeg", "leftLowerLeg", "leftFoot",
    "rightUpperLeg", "rightLowerLeg", "rightFoot",
)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_fbx_meshes(path: Path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(path), use_image_search=False, use_anim=False)
    bpy.context.view_layer.update()
    added = set(bpy.data.objects) - before
    meshes = [o for o in added if o.type == "MESH"]
    if not meshes:
        raise ValueError(f"No meshes in {path}")
    for o in meshes:
        world = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
        o.data.transform(world)
    for o in added - set(meshes):
        bpy.data.objects.remove(o, do_unlink=True)
    return meshes


def load_donor_armature(blend_path: Path):
    with bpy.data.libraries.load(str(blend_path), link=False) as (data_from, data_to):
        arm_names = list(data_from.armatures)
        if not arm_names:
            raise ValueError(f"No armature found in donor {blend_path}")
        data_to.armatures = [arm_names[0]]
    arm_data = data_to.armatures[0]
    arm_obj = bpy.data.objects.new("LocalHumanoidRig", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    return arm_obj


def world_bbox(meshes):
    pts = [v.co for o in meshes for v in o.data.vertices]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def arm_bbox(arm_obj):
    pts = []
    for b in arm_obj.data.bones:
        pts.append(arm_obj.matrix_world @ b.head_local)
        pts.append(arm_obj.matrix_world @ b.tail_local)
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def fit_armature_to_target(arm_obj, meshes):
    t_lo, t_hi = world_bbox(meshes)
    t_size = t_hi - t_lo
    t_cx = (t_lo.x + t_hi.x) * 0.5
    t_cy = (t_lo.y + t_hi.y) * 0.5

    bpy.context.view_layer.update()
    a_lo, a_hi = arm_bbox(arm_obj)
    a_size = a_hi - a_lo
    a_cx = (a_lo.x + a_hi.x) * 0.5
    a_cy = (a_lo.y + a_hi.y) * 0.5

    # Scale Z to match ~95% of mesh height (head top bone sits inside crown)
    sz = (t_size.z * 0.94) / max(a_size.z, 1e-6)
    sx = (t_size.x * 0.92) / max(a_size.x, 1e-6) if t_size.x > 0.5 * t_size.z else sz
    # Blend X mildly toward Z so narrow arms still fit cleanly
    sx = 0.65 * sx + 0.35 * sz
    sy = sz

    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    for eb in arm_obj.data.edit_bones:
        for attr in ("head", "tail"):
            p = getattr(eb, attr)
            setattr(eb, attr, Vector((
                (p.x - a_cx) * sx + t_cx,
                (p.y - a_cy) * sy + t_cy,
                (p.z - a_lo.z) * sz + t_lo.z,
            )))
    bpy.ops.object.mode_set(mode="OBJECT")
    return {
        "bone_count": len(arm_obj.data.bones),
        "target_height": round(t_size.z, 4),
        "scale_xyz": [round(sx, 4), round(sy, 4), round(sz, 4)],
    }


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--target", required=True)
    p.add_argument("--donor", default=r"D:\anime-character-studio\assets\clean_core\female\female.blend")
    p.add_argument("--out", required=True)
    args = p.parse_args(argv)

    clear_scene()
    meshes = import_fbx_meshes(Path(args.target).resolve())
    arm_obj = load_donor_armature(Path(args.donor).resolve())
    stats = fit_armature_to_target(arm_obj, meshes)

    # Create minimal empty-parent skinning on target meshes (rig.mjs bones only reads bone layout)
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
        mod = m.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        m.parent = arm_obj
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj

    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.fbx(
        filepath=str(out_path),
        use_selection=True,
        object_types={"ARMATURE", "MESH"},
        bake_anim=False,
        add_leaf_bones=False,
        axis_forward="-Z",
        axis_up="Y",
        bake_space_transform=True,
        apply_scale_options="FBX_SCALE_ALL",
    )
    print(json.dumps({"output": str(out_path), "donor": str(args.donor), **stats}))


if __name__ == "__main__":
    main()
