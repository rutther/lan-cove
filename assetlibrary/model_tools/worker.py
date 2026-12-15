"""Runs only inside the managed Blender process, never in the HTTP server."""
import json
from pathlib import Path
import runpy
import math
import re
import sys

import bpy

args = sys.argv[sys.argv.index("--") + 1:]
output, profile = (Path(x).resolve() for x in args[:2])


def dump(name, value):
    (output / name).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf8")


paths = {key: bpy.utils.user_resource(key, create=True) for key in ("CONFIG", "SCRIPTS", "DATAFILES")}
if not all(value and Path(value).resolve().is_relative_to(profile) for value in paths.values()):
    raise RuntimeError("Blender profile is not isolated")
if bpy.app.online_access or bpy.context.preferences.filepaths.use_scripts_auto_execute:
    raise RuntimeError("Blender must run offline with automatic scripts disabled")
dump("runtime.json", dict(binary=bpy.app.binary_path, paths=paths, version=".".join(map(str, bpy.app.version)),
                          online=bpy.app.online_access, autoexec=False))


class Kit:
    """Blender axes, metres. Only the manifest converts placements to Y up."""
    def __init__(self):
        self.parts = {}
        self.instances = []
        self.assemblies = []
        self.title = ""
        self.group = ""
        self.notes = ""

    def part(self, key, name, objects):
        objects = list(objects)
        if (not re.fullmatch(r"[a-z][a-z0-9_-]{0,47}", key) or key in self.parts or not objects
                or any(o.type != "MESH" or o.parent or not o.data.polygons for o in objects)):
            raise ValueError("Expected unique part key and unparented mesh objects: " + key)
        if len(set(objects)) != len(objects) or set(objects).intersection(o for _, items in self.parts.values() for o in items):
            raise ValueError("Each mesh object belongs to one part. Use place() for copies.")
        self.parts[key] = (name, objects)

    def place(self, key, uid, name, xyz=(0, 0, 0), yaw=0):
        x, y, z = xyz
        self.instances.append(dict(part=key, id=uid, name=name, position=[x, z, -y],
                                   rotation=[0, yaw, 0], scale=[1, 1, 1]))
        return uid

    def assembly(self, uid, name, members, xyz=(0, 0, 0)):
        x, y, z = xyz
        self.assemblies.append(dict(id=uid, name=name, members=list(members),
                                    position=[x, z, -y], rotation=[0, 0, 0]))
        return uid

    def lathe(self, name, profile, material, segments=64):
        """Closed solid, radius / height pairs in metres, bottom to top."""
        if not 8 <= segments <= 512 or len(profile) < 2 or any(r <= 0 for r, z in profile):
            raise ValueError("Invalid lathe profile")
        n = segments
        angles = [2 * math.pi * i / n for i in range(n)]
        vertices = [(r*math.cos(t), r*math.sin(t), z) for r,z in profile for t in angles]
        faces = [tuple(reversed(range(n)))]
        for j in range(len(profile)-1):
            for i in range(n):
                a, b = j*n+i, j*n+(i+1)%n
                faces.append((a,b,b+n,a+n))
        faces.append(tuple(range(len(vertices)-n,len(vertices))))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(vertices, [], faces)
        mesh.update()
        for f in list(mesh.polygons)[1:-1]:
            f.use_smooth = abs(f.normal.z) < .999
        mesh.materials.append(material)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj

    def finish(self):
        if not self.instances or not all(isinstance(x, str) and x.strip()
                                         for x in (self.title, self.group, self.notes)):
            raise ValueError("Set title, group, notes and place at least one part")
        if set(self.parts) != {i["part"] for i in self.instances}:
            raise ValueError("Declared parts and placed parts differ")
        ids = [row["id"] for row in self.instances + self.assemblies]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate instance or assembly ID")
        if len(self.instances) > 512:
            raise ValueError("Too many instances. Split the scene into assemblies of up to 512 instances.")
        scene = bpy.context.scene
        if set(scene.objects) != {o for _, items in self.parts.values() for o in items}:
            raise ValueError("Unregistered objects in source scene")
        metadata = {}
        for key, (name, objects) in self.parts.items():
            bpy.ops.object.select_all(action="DESELECT")
            for obj in objects:
                obj.select_set(True)
            bpy.context.view_layer.objects.active = objects[0]
            bpy.context.view_layer.update()
            ok = bpy.ops.export_scene.gltf(filepath=str(output / (key+".glb")), export_format="GLB",
                                            use_selection=True, export_yup=True, export_animations=False,
                                            export_apply=True, export_cameras=False, export_lights=False)
            if "FINISHED" not in ok:
                raise RuntimeError("Export failed: "+key)
            metadata[key] = name
        bpy.ops.object.select_all(action="DESELECT")
        used = set()
        for row in self.instances:
            key = row["part"]
            pivot = bpy.data.objects.new(row["name"], None)
            pivot["lancove_id"] = row["id"]
            pivot["lancove_part"] = key
            pivot.empty_display_size = .025
            scene.collection.objects.link(pivot)
            x, z, neg_y = row["position"]
            pivot.location = (x, -neg_y, z)
            pivot.rotation_euler.z = math.radians(row["rotation"][1])
            for source in self.parts[key][1]:
                obj = source
                if key in used:
                    obj = source.copy()
                    scene.collection.objects.link(obj)
                obj.parent = pivot
            used.add(key)
        bpy.context.view_layer.update()
        scene["lancove_notes"] = self.notes
        scene["lancove_assemblies"] = json.dumps(self.assemblies, ensure_ascii=False)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(output / "assembly.blend"), compress=True)
        dump("draft.json", dict(title=self.title, group=self.group, notes=self.notes, models=metadata,
                                instances=self.instances, assemblies=self.assemblies))


def render_cover(scene):
    """Frame world-space bounds after saving the editable file. No lights baked into assets."""
    from mathutils import Vector
    bounds = [obj.matrix_world @ Vector(corner)
              for obj in scene.objects if obj.type == "MESH" for corner in obj.bound_box]
    low = Vector([min(v[i] for v in bounds) for i in range(3)])
    high = Vector([max(v[i] for v in bounds) for i in range(3)])
    focus = (low + high) * .5
    size = max(high-low)
    if size <= 0 or not math.isfinite(size):
        raise ValueError("Empty or invalid assembly bounds")
    camera = bpy.data.cameras.new("Preview")
    eye = bpy.data.objects.new("Preview", camera)
    scene.collection.objects.link(eye)
    scene.camera = eye
    camera.type = 'ORTHO'
    camera.clip_start = size / 1000
    camera.clip_end = size * 12
    eye.location = focus + Vector((1.2, -3.4, .94)) * size
    eye.rotation_euler = (focus - eye.location).to_track_quat('-Z', 'Y').to_euler()
    inverse = eye.rotation_euler.to_matrix().transposed()
    projected = [inverse @ (point-focus) for point in bounds]
    width, height = 800, 460
    camera.ortho_scale = 2.18 * max(max(abs(v.x), abs(v.y)*width/height) for v in projected)
    scene.world = bpy.data.worlds.new("Preview")
    scene.world.color = (.19, .21, .25)
    for offset, energy, w, h, tint in (
        ((-1.2,-1.6,1.3), 120,.8,2.2,(1,.93,.84)),
        ((1.3,-.8,1.5), 100,.4,2,(.8,.9,1)),
        ((.25,1.5,1.1), 115,1.1,1.7,(.75,.87,1)),
        ((.1,-1.4,.03), 23,.25,1.5,(1,1,1)),
    ):
        light = bpy.data.lights.new("Preview", 'AREA')
        light.shape = 'RECTANGLE'
        light.size, light.size_y = size*w, size*h
        light.energy = energy * size**2
        light.color = tint
        lamp = bpy.data.objects.new("Preview", light)
        scene.collection.objects.link(lamp)
        lamp.location = focus + Vector(offset) * size
        lamp.rotation_euler = (focus - lamp.location).to_track_quat('-Z','Y').to_euler()
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 6
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = str(output / "cover.png")
    bpy.ops.render.render(write_still=True)


if len(args) == 3:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    model = Kit()
    runpy.run_path(args[2])["build"](model)
    model.finish()
    render_cover(bpy.context.scene)
