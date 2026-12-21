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
    # Separate body mesh from head/hair so long hair behind the back never skews Y centering or arm height.
    body_meshes = [m for m in meshes if "body" in m.name.lower() and "head" not in m.name.lower()]
    if not body_meshes:
        body_meshes = meshes

    t_lo, t_hi = world_bbox(meshes)
    b_lo, b_hi = world_bbox(body_meshes)
    t_size = t_hi - t_lo
    t_cx = (b_lo.x + b_hi.x) * 0.5

    # Measure actual hand centers (left = +X, right = -X) from outer arm/hand vertices of Body.
    b_pts = [v.co for o in body_meshes for v in o.data.vertices]
    hand_l_pts = [p for p in b_pts if p.x > b_hi.x * 0.78]
    hand_r_pts = [p for p in b_pts if p.x < b_lo.x * 0.78]
    hand_pts = hand_l_pts + hand_r_pts
    if hand_pts:
        t_cy = sum(p.y for p in hand_pts) / len(hand_pts)
        hand_target_z = sum(p.z for p in hand_pts) / len(hand_pts)
    else:
        t_cy = (b_lo.y + b_hi.y) * 0.5
        hand_target_z = None

    bpy.context.view_layer.update()
    a_lo, a_hi = arm_bbox(arm_obj)
    a_size = a_hi - a_lo
    a_cx = (a_lo.x + a_hi.x) * 0.5

    # Use arm/hand bones' Y as the reference Y axis (not Toes/Head extreme bbox!).
    arm_y_bones = [b for b in arm_obj.data.bones if any(k in b.name.lower() for k in ("hand", "upperarm", "lowerarm", "arm"))]
    if arm_y_bones:
        a_cy = sum((arm_obj.matrix_world @ b.head_local).y for b in arm_y_bones) / len(arm_y_bones)
    else:
        a_cy = (a_lo.y + a_hi.y) * 0.5

    # Scale Z to match ~95% of mesh height (head top bone sits inside crown)
    sz = (t_size.z * 0.94) / max(a_size.z, 1e-6)
    sx = (t_size.x * 0.92) / max(a_size.x, 1e-6) if t_size.x > 0.5 * t_size.z else sz
    # Blend X mildly toward Z so narrow arms still fit cleanly
    sx = 0.65 * sx + 0.35 * sz
    sy = sz

    # Check how far the scaled arm bones would sit from the real hand mesh Z center.
    hand_dz = 0.0
    if hand_target_z is not None and arm_y_bones:
        hand_bones = [b for b in arm_obj.data.bones if "hand" in b.name.lower()]
        ref_bones = hand_bones if hand_bones else arm_y_bones
        cur_hand_z = sum(((arm_obj.matrix_world @ b.head_local).z - a_lo.z) * sz + t_lo.z for b in ref_bones) / len(ref_bones)
        hand_dz = hand_target_z - cur_hand_z

    # Also measure thumb mesh center (front half of outer hand band) so thumb bones stay inside the hand mesh.
    thumb_l_pts = [p for p in hand_l_pts if p.y < t_cy - 0.015]
    thumb_r_pts = [p for p in hand_r_pts if p.y < t_cy - 0.015]

    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    arm_kws = ("shoulder", "upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "little", "pinky")
    for eb in arm_obj.data.edit_bones:
        is_arm_bone = any(k in eb.name.lower() for k in arm_kws)
        dz_bone = hand_dz if is_arm_bone else 0.0
        for attr in ("head", "tail"):
            p = getattr(eb, attr)
            setattr(eb, attr, Vector((
                (p.x - a_cx) * sx + t_cx,
                (p.y - a_cy) * sy + t_cy,
                (p.z - a_lo.z) * sz + t_lo.z + dz_bone,
            )))

    # Clamp Thumb edit bones into the actual hand/thumb Y/Z envelope so ARMATURE_AUTO never misses thumb_intermediate.
    thumb_clamped = 0
    for side, side_pts in (("_l", thumb_l_pts or hand_l_pts), ("_r", thumb_r_pts or hand_r_pts)):
        if not side_pts:
            continue
        y_lo = min(p.y for p in side_pts) + 0.004
        y_hi = max(p.y for p in side_pts) - 0.004
        z_lo = min(p.z for p in side_pts) + 0.004
        z_hi = max(p.z for p in side_pts) - 0.004
        if y_lo > y_hi:
            y_lo = y_hi = (y_lo + y_hi) * 0.5
        if z_lo > z_hi:
            z_lo = z_hi = (z_lo + z_hi) * 0.5
        for eb in arm_obj.data.edit_bones:
            nm = eb.name.lower()
            if "thumb" not in nm or not nm.endswith(side):
                continue
            for attr in ("head", "tail"):
                p = getattr(eb, attr)
                ny = min(max(p.y, y_lo), y_hi)
                nz = min(max(p.z, z_lo), z_hi)
                if ny != p.y or nz != p.z:
                    setattr(eb, attr, Vector((p.x, ny, nz)))
                    thumb_clamped += 1
    bpy.ops.object.mode_set(mode="OBJECT")
    return {
        "bone_count": len(arm_obj.data.bones),
        "target_height": round(t_size.z, 4),
        "target_hand_cy": round(t_cy, 4),
        "hand_dz_applied": round(hand_dz, 4),
        "thumb_endpoints_clamped": thumb_clamped,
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
