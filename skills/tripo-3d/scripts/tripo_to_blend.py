#!/usr/bin/env python3
"""
Convert a Tripo 3D export into a clean, self-contained Blender project.

Run inside Blender (headless is fine):

    blender --background --factory-startup --python tripo_to_blend.py -- \
        --input "asset.glb" --output "asset.blend" \
        [--name "asset"] [--preview "asset-preview.png"] \
        [--metadata "metadata.json"] [--report "asset-report.json"] \
        [--no-studio] [--no-verify] [--engine auto|eevee|workbench|cycles]

The script:
  * imports GLB/GLTF, FBX, OBJ, STL or USD;
  * moves the imported asset into its own "Tripo · <name>" collection;
  * packs every referenced texture so the .blend is self-contained;
  * adds a neutral studio camera + 3-light rig in a separate "Studio" collection;
  * stores provenance (brief, Tripo prompt, model, credits) on the scene;
  * renders a preview (best effort), saves the .blend, reopens it to verify it
    loads, and prints one machine-readable line:
        TRIPO_BLEND_RESULT {json}
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
import traceback
from datetime import datetime, timezone

import bpy
from mathutils import Vector


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    parser = argparse.ArgumentParser(prog="tripo_to_blend.py", add_help=True)
    parser.add_argument("--input", required=True, help="Downloaded Tripo model file.")
    parser.add_argument("--output", required=True, help="Target .blend path.")
    parser.add_argument("--name", default="", help="Asset display name.")
    parser.add_argument("--preview", default="", help="Optional preview PNG path.")
    parser.add_argument("--metadata", default="", help="Optional JSON file with prompt/task metadata.")
    parser.add_argument("--report", default="", help="Optional JSON report path.")
    parser.add_argument("--no-studio", action="store_true", help="Do not create camera/lights.")
    parser.add_argument("--no-verify", action="store_true", help="Do not reopen the saved .blend.")
    parser.add_argument("--engine", choices=["auto", "eevee", "workbench", "cycles"], default="auto")
    parser.add_argument("--resolution", type=int, default=1024, help="Preview resolution (square).")
    return parser.parse_args(argv)


def clean_name(value: str, fallback: str = "Tripo Asset") -> str:
    value = " ".join(str(value or "").split()).strip()
    return value or fallback


def safe_file_stem(value: str) -> str:
    stem = clean_name(value, "tripo-asset")
    for ch in '<>:"/\\|?*':
        stem = stem.replace(ch, "-")
    stem = stem.strip(". -") or "tripo-asset"
    return stem[:80]


def import_model(path: str):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    elif ext == ".obj":
        if hasattr(bpy.ops.wm, "obj_import"):
            bpy.ops.wm.obj_import(filepath=path)
        else:
            bpy.ops.import_scene.obj(filepath=path)
    elif ext == ".stl":
        if hasattr(bpy.ops.wm, "stl_import"):
            bpy.ops.wm.stl_import(filepath=path)
        else:
            bpy.ops.import_mesh.stl(filepath=path)
    elif ext in (".usd", ".usdz", ".usdc", ".usda"):
        bpy.ops.wm.usd_import(filepath=path)
    else:
        raise ValueError(f"Unsupported input format: {ext or '(none)'}. Supported: GLB, GLTF, FBX, OBJ, STL, USD.")


def world_bounds(mesh_objects):
    lo = Vector((math.inf, math.inf, math.inf))
    hi = Vector((-math.inf, -math.inf, -math.inf))
    found = False
    for obj in mesh_objects:
        try:
            for corner in obj.bound_box:
                p = obj.matrix_world @ Vector(corner)
                lo.x = min(lo.x, p.x)
                lo.y = min(lo.y, p.y)
                lo.z = min(lo.z, p.z)
                hi.x = max(hi.x, p.x)
                hi.y = max(hi.y, p.y)
                hi.z = max(hi.z, p.z)
                found = True
        except Exception:
            continue
    if not found:
        return Vector((0, 0, 0)), Vector((1, 1, 1))
    return lo, hi


def collect_stats():
    depsgraph = bpy.context.evaluated_depsgraph_get()
    mesh_objects = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    armatures = [obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE"]
    vertices = 0
    polygons = 0
    triangles = 0
    for obj in mesh_objects:
        try:
            eval_obj = obj.evaluated_get(depsgraph)
            mesh = eval_obj.to_mesh()
            if mesh is None:
                continue
            vertices += len(mesh.vertices)
            polygons += len(mesh.polygons)
            mesh.calc_loop_triangles()
            triangles += len(mesh.loop_triangles)
            eval_obj.to_mesh_clear()
        except Exception:
            continue

    lo, hi = world_bounds(mesh_objects)
    dims = [round(max(0.0, hi[i] - lo[i]), 4) for i in range(3)]
    center = [round((hi[i] + lo[i]) * 0.5, 4) for i in range(3)]

    images = [img for img in bpy.data.images if img.name not in ("Render Result", "Viewer Node")]
    packed = [img for img in images if img.packed_file is not None]
    materials = sorted({mat.name for mat in bpy.data.materials})
    bones = sum(len(arm.data.bones) for arm in armatures if arm.data is not None)
    return {
        "meshObjects": len(mesh_objects),
        "vertices": vertices,
        "polygons": polygons,
        "triangles": triangles,
        "materials": len(materials),
        "materialNames": materials[:40],
        "images": len(images),
        "packedImages": len(packed),
        "unpackedImages": [img.name for img in images if img.packed_file is None][:20],
        "armatures": len(armatures),
        "bones": bones,
        "bounds": {"min": [round(v, 4) for v in lo], "max": [round(v, 4) for v in hi]},
        "dimensionsMeters": dims,
        "centerMeters": center,
    }


def pack_images():
    packed = 0
    failed = []
    for img in list(bpy.data.images):
        if img.name in ("Render Result", "Viewer Node"):
            continue
        if img.packed_file is not None:
            packed += 1
            continue
        try:
            if img.source == "FILE" and img.size[0] > 0 and img.size[1] > 0:
                img.pack()
                if img.packed_file is not None:
                    packed += 1
                else:
                    failed.append(img.name)
        except Exception:
            failed.append(img.name)
    try:
        bpy.ops.file.pack_all()
    except Exception:
        pass
    return packed, sorted(set(failed))


def move_to_collection(collection, objects):
    for obj in objects:
        try:
            for coll in list(obj.users_collection):
                coll.objects.unlink(obj)
        except Exception:
            pass
        try:
            collection.objects.link(obj)
        except Exception:
            pass


def look_at(obj, target, direction, distance=1.0):
    direction = Vector(direction).normalized()
    obj.location = Vector(target) + direction * distance
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = (-direction).to_track_quat("-Z", "Y")


def build_studio(scene, bounds_min, bounds_max):
    lo = Vector(bounds_min)
    hi = Vector(bounds_max)
    center = (lo + hi) * 0.5
    size = hi - lo
    radius = max(size.length * 0.5, 0.05)

    studio = bpy.data.collections.new("Studio")
    scene.collection.children.link(studio)

    cam_data = bpy.data.cameras.new("Tripo_Camera")
    cam_data.angle = math.radians(35.0)
    cam_data.clip_start = max(0.01, radius * 0.005)
    cam_data.clip_end = max(1000.0, radius * 200.0)
    cam = bpy.data.objects.new("Tripo_Camera", cam_data)
    studio.objects.link(cam)
    view_dir = Vector((1.05, -1.55, 0.82)).normalized()
    distance = radius / math.tan(cam_data.angle * 0.5) * 1.15
    look_at(cam, center, view_dir, distance)
    scene.camera = cam

    # Sun lights are scale-independent and render identically in EEVEE/Workbench.
    key_data = bpy.data.lights.new("Tripo_Key", "SUN")
    key_data.energy = 3.6
    key_data.angle = math.radians(6)
    key_data.color = (1.0, 0.96, 0.9)
    key = bpy.data.objects.new("Tripo_Key", key_data)
    studio.objects.link(key)
    look_at(key, center, Vector((1.0, -1.2, 1.7)), 10.0)

    fill_data = bpy.data.lights.new("Tripo_Fill", "SUN")
    fill_data.energy = 1.4
    fill_data.angle = math.radians(15)
    fill_data.color = (0.82, 0.9, 1.0)
    fill = bpy.data.objects.new("Tripo_Fill", fill_data)
    studio.objects.link(fill)
    look_at(fill, center, Vector((-1.6, -0.7, 0.9)), 10.0)

    rim_data = bpy.data.lights.new("Tripo_Rim", "SUN")
    rim_data.energy = 2.4
    rim_data.angle = math.radians(8)
    rim_data.color = (1.0, 1.0, 1.0)
    rim = bpy.data.objects.new("Tripo_Rim", rim_data)
    studio.objects.link(rim)
    look_at(rim, center, Vector((-0.4, 1.7, 1.3)), 10.0)

    world = bpy.data.worlds.get("Tripo_World") or bpy.data.worlds.new("Tripo_World")
    scene.world = world
    world.use_nodes = True
    nodes = world.node_tree.nodes
    background = nodes.get("Background")
    if background is not None:
        background.inputs[0].default_value = (0.035, 0.04, 0.055, 1.0)
        background.inputs[1].default_value = 0.6
    return studio, cam


def set_render_engine(scene, requested):
    order = {
        "eevee": ["BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"],
        "workbench": ["BLENDER_WORKBENCH"],
        "cycles": ["CYCLES"],
        "auto": ["BLENDER_EEVEE", "BLENDER_EEVEE_NEXT", "BLENDER_WORKBENCH", "CYCLES"],
    }[requested]
    last_error = None
    for engine in order:
        try:
            scene.render.engine = engine
            if engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
                try:
                    scene.eevee.taa_render_samples = 32
                except Exception:
                    pass
            elif engine == "CYCLES":
                try:
                    scene.cycles.samples = 24
                    scene.cycles.use_denoising = True
                except Exception:
                    pass
            elif engine == "BLENDER_WORKBENCH":
                try:
                    scene.display.shading.light = "STUDIO"
                    scene.display.shading.color_type = "TEXTURE"
                    scene.display.shading.show_shadows = True
                    scene.display.shading.show_cavity = True
                except Exception:
                    pass
            return engine
        except Exception as exc:
            last_error = exc
    raise RuntimeError(f"No usable render engine: {last_error}")


def render_preview(scene, preview_path, engine, resolution, warnings):
    os.makedirs(os.path.dirname(os.path.abspath(preview_path)), exist_ok=True)
    try:
        if scene.world is None:
            world = bpy.data.worlds.new("Tripo_World")
            scene.world = world
        scene.render.resolution_x = int(resolution)
        scene.render.resolution_y = int(resolution)
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = "RGBA"
        scene.render.film_transparent = False
        scene.render.filepath = os.path.abspath(preview_path)
        try:
            scene.view_settings.look = "AgX - Medium High Contrast"
        except Exception:
            pass
        bpy.ops.render.render(write_still=True)
        if os.path.exists(preview_path):
            return "/".join(("ok", engine))
        warnings.append(f"Render finished without writing {preview_path}")
    except Exception as exc:
        warnings.append(f"Preview render failed ({engine}): {exc}")
    return "failed"


def add_provenance(scene, metadata, input_path, output_path, asset_name):
    meta = metadata if isinstance(metadata, dict) else {}
    record = {
        "asset": asset_name,
        "source": "Tripo 3D",
        "sourceFile": os.path.abspath(input_path),
        "blendFile": os.path.abspath(output_path),
        "importedAt": datetime.now(timezone.utc).isoformat(),
    }
    for key in ("brief", "prompt", "model", "credits", "taskUrl", "projectUrl", "generatedAt", "textureSize", "topology", "faceLimit", "tPose"):
        if key in meta and meta[key] not in (None, ""):
            record[key] = meta[key]
    # Blender custom properties accept str / int / float / lists of numbers.
    scene["tripo_asset"] = asset_name
    scene["tripo_source"] = "Tripo 3D"
    scene["tripo_source_file"] = os.path.abspath(input_path)
    scene["tripo_metadata_json"] = json.dumps(record, ensure_ascii=False)[:6000]
    for key in ("brief", "prompt", "model", "credits", "task_url"):
        if key in meta and meta[key] not in (None, ""):
            try:
                scene[f"tripo_{key}"] = str(meta[key])[:3000]
            except Exception:
                pass

    lines = [
        "Tripo 3D -> Blender project",
        "===========================",
        f"Asset: {asset_name}",
        f"Source: Tripo 3D ({os.path.basename(input_path)})",
        f"Imported: {record['importedAt']}",
        "",
    ]
    for key, label in (
        ("brief", "User brief"),
        ("prompt", "Tripo prompt"),
        ("model", "Model / mode"),
        ("credits", "Credit cost"),
        ("taskUrl", "Tripo task URL"),
    ):
        if key in record:
            lines.append(f"{label}: {record[key]}")
    if len(lines) > 3:
        lines.append("")
    lines.append("All textures are packed or internal; the file can be moved safely.")
    lines.append("Collections: 'Tripo · <name>' holds the imported asset; 'Studio' holds camera and lights.")
    text = bpy.data.texts.get("Tripo_Info") or bpy.data.texts.new("Tripo_Info")
    text.clear()
    text.write("\n".join(lines))
    return record


def main():
    args = parse_args()
    input_path = os.path.abspath(args.input)
    output_path = os.path.abspath(args.output)
    preview_path = os.path.abspath(args.preview) if args.preview else ""
    if not os.path.isfile(input_path):
        raise FileNotFoundError(f"Input model not found: {input_path}")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    asset_name = clean_name(args.name or os.path.splitext(os.path.basename(input_path))[0])

    metadata = {}
    if args.metadata:
        try:
            with open(args.metadata, "r", encoding="utf-8-sig") as handle:
                metadata = json.load(handle)
        except Exception as exc:
            raise RuntimeError(f"Could not read metadata JSON: {exc}") from exc

    warnings = []
    started = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.name = f"Tripo · {asset_name}"[:60]

    import_model(input_path)
    bpy.context.view_layer.update()
    imported = list(scene.objects)
    if not imported:
        raise RuntimeError("The importer created no objects.")

    asset_collection = bpy.data.collections.new(("Tripo · " + asset_name)[:60])
    scene.collection.children.link(asset_collection)
    move_to_collection(asset_collection, imported)
    # Drop empty importer-created scene collections so the outliner stays tidy.
    for coll in list(scene.collection.children):
        if coll is asset_collection:
            continue
        try:
            if len(coll.objects) == 0 and len(coll.children) == 0 and coll.name != "Studio":
                bpy.data.collections.remove(coll)
        except Exception:
            pass

    stats_before = collect_stats()
    packed, unpack_failures = pack_images()
    if unpack_failures:
        warnings.append("Some images could not be packed: " + ", ".join(unpack_failures))
    stats = collect_stats()

    if not args.no_studio:
        try:
            build_studio(scene, stats["bounds"]["min"], stats["bounds"]["max"])
        except Exception as exc:
            warnings.append(f"Studio rig could not be built: {exc}")

    # Make the imported asset the active selection for a friendly first open.
    try:
        bpy.ops.object.select_all(action="DESELECT")
        for obj in asset_collection.objects:
            obj.select_set(True)
        first_mesh = next((obj for obj in asset_collection.objects if obj.type == "MESH"), None)
        if first_mesh is not None:
            bpy.context.view_layer.objects.active = first_mesh
    except Exception:
        pass

    add_provenance(scene, metadata, input_path, output_path, asset_name)

    engine_used = ""
    render_status = "skipped"
    if preview_path and not args.no_studio:
        try:
            engine_used = set_render_engine(scene, args.engine)
            render_status = render_preview(scene, preview_path, engine_used, args.resolution, warnings)
        except Exception as exc:
            warnings.append(f"Preview render could not start: {exc}")
            render_status = "failed"

    # Keep the file opening with material colors visible in Solid mode where possible.
    try:
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type == "VIEW_3D":
                    for space in area.spaces:
                        if space.type == "VIEW_3D":
                            space.shading.type = "MATERIAL"
    except Exception:
        pass

    try:
        bpy.ops.wm.save_as_mainfile(filepath=output_path, compress=True)
    except Exception:
        # Some builds dislike the operator from an empty factory scene; save_mainfile is equivalent.
        bpy.ops.wm.save_mainfile(filepath=output_path, compress=True)

    verified = False
    verify_error = ""
    if not args.no_verify:
        try:
            bpy.ops.wm.open_mainfile(filepath=output_path)
            reopened = collect_stats()
            verified = reopened["meshObjects"] > 0 and reopened["images"] == reopened["packedImages"]
            if not verified:
                warnings.append("Re-opened file check reported unpaced or missing meshes.")
            stats = reopened
        except Exception as exc:
            verify_error = str(exc)

    report = {
        "ok": bool(verified or args.no_verify),
        "input": input_path,
        "output": output_path,
        "preview": preview_path if render_status.startswith("ok") else "",
        "name": asset_name,
        "engine": engine_used,
        "renderStatus": render_status,
        "verified": verified,
        "verifyError": verify_error,
        "packedImages": packed,
        "stats": stats,
        "statsBeforePacking": stats_before,
        "warnings": warnings,
        "elapsedSeconds": round(time.time() - started, 2),
        "fileSizeBytes": os.path.getsize(output_path) if os.path.exists(output_path) else 0,
        "metadata": metadata,
        "generatedAt": datetime.now(timezone.utc).isoformat(),
    }
    if args.report:
        try:
            os.makedirs(os.path.dirname(os.path.abspath(args.report)), exist_ok=True)
            with open(args.report, "w", encoding="utf-8") as handle:
                json.dump(report, handle, ensure_ascii=False, indent=2)
        except Exception as exc:
            report["warnings"].append(f"Report could not be written: {exc}")
    print("TRIPO_BLEND_RESULT " + json.dumps(report, ensure_ascii=True))
    if not report["ok"]:
        sys.exit(2)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("TRIPO_BLEND_ERROR " + json.dumps({
            "ok": False,
            "error": str(exc),
            "traceback": traceback.format_exc()[-4000:],
        }, ensure_ascii=True))
        sys.exit(1)
