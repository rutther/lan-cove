"""Build the original, generic GLB samples and their matching stills with Blender."""
from math import pi
from pathlib import Path

import bpy
from mathutils import Vector

OUT = Path(__file__).resolve().parents[1] / "assetlibrary" / "demo"
OUT.mkdir(parents=True, exist_ok=True)


def material(name, rgb, metal=0, rough=.36):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    return m


def finish(obj, name, mat, bevel=.025):
    obj.name = name
    obj.data.materials.append(mat)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = obj.modifiers.new("Edge radius", "BEVEL")
        mod.width, mod.segments = bevel, 3
        mod = obj.modifiers.new("Surface normals", "WEIGHTED_NORMAL")
        mod.keep_sharp = True
    return obj


def box(name, pos, size, mat, bevel=.025):
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
    obj = bpy.context.object
    obj.dimensions = size
    return finish(obj, name, mat, bevel)


def cyl(name, pos, radius, depth, mat, axis="Z", bevel=.012):
    rot = {"X": (0, pi/2, 0), "Y": (pi/2, 0, 0), "Z": (0, 0, 0)}[axis]
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=radius, depth=depth, location=pos, rotation=rot)
    obj = bpy.context.object
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices) == 4
    return finish(obj, name, mat, bevel)


def conveyor(revision):
    for x in [-1.35, 1.35]:
        for y in [-.54, .54]:
            box("Upright", (x, y, .43), (.15, .13, .78), graphite)
            box("Foot", (x, y, .06), (.34, .24, .095), steel)
        box("Stretcher", (x, 0, .25), (.10, 1.08, .11), graphite)
    for y in [-.60, .60]:
        box("Side rail", (0, y, .88), (3.55, .11, .23), green)
        box("Flange", (0, y, .998), (3.53, .14, .035), steel)
        for x in [-1.62, -.94, 0, .94, 1.62]:
            cyl("Rail fastener", (x, y*1.105, .88), .034, .018, steel, "Y", .003)
    count = 12 if revision == 1 else 16
    for i in range(count):
        x = -1.61 + 3.22*i/(count-1)
        cyl("Roller", (x, 0, .98), .089, 1.10, steel, "Y", .009)
    box("Drive", (-1.14, -.77, .84), (.40, .23, .33), orange)
    cyl("Motor casing", (-1.14, -.94, .83), .135, .16, graphite, "Y")


def sensor(_):
    box("Right angle bracket", (0, .07, .08), (1.12, .91, .13), steel)
    box("Bracket flange", (0, .44, .55), (1.12, .12, 1.04), steel)
    box("Enclosure", (0, 0, .83), (.92, .7, 1.34), green, .105)
    box("Optical face", (0, -.365, .92), (.77, .09, .96), graphite, .06)
    for z, r in [(1.12, .20), (.73, .15)]:
        cyl("Bezel", (0, -.43, z), r, .105, steel, "Y")
        cyl("Lens", (0, -.494, z), r*.78, .04, glass, "Y", .017)
    cyl("Connector", (.53, .04, .53), .13, .20, steel, "X")
    for x in [-.28, .28]:
        cyl("Mounting screw", (x, -.13, .162), .055, .037, graphite)
    box("Indicator", (0, -.03, 1.511), (.38, .13, .036), orange, .014)


def cylinder(_):
    for x in [-.76,.76]:
        box("End cap", (x, 0, .57), (.24, .79, .81), green, .065)
        box("Mounting foot", (x, 0, .08), (.42, 1.00, .13), graphite)
        for y in [-.3,.3]:
            for z in [.29,.86]:
                cyl("Tie rod end", (x+(.14 if x>0 else -.14),y,z), .044, .06, steel,"X")
        cyl("Port boss", (x, .02, 1.015), .10, .12, orange)
        cyl("Port", (x,.02,1.08), .058, .02, graphite)
    cyl("Barrel", (0,0,.57), .365, 1.48, steel,"X")
    for y in [-.30,.30]:
        for z in [.28,.86]:
            cyl("Tie rod", (0,y,z), .033, 1.52, graphite,"X")
    cyl("Gland", (.94,0,.57), .20, .20, graphite,"X")
    cyl("Piston rod", (1.31,0,.57), .09, .63, steel,"X")
    cyl("Clevis pin end", (1.67,0,.57), .14, .18, orange,"X")


def area(name, pos, power, size, color, center):
    bpy.ops.object.light_add(type="AREA", location=pos)
    light = bpy.context.object
    light.name, light.data.energy, light.data.shape, light.data.size = name, power, "DISK", size
    light.data.color = color
    light.rotation_euler = (center-light.location).to_track_quat("-Z","Y").to_euler()


def make(slug, fn, revision, ground):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    global steel, graphite, green, orange, glass
    steel = material("Brushed aluminium", (.49,.58,.62), .82, .28)
    graphite = material("Graphite", (.046,.061,.066), .48, .32)
    green = material("Deep teal enamel", (.031,.215,.185), .48, .25)
    orange = material("Amber polymer", (.91,.31,.035), .12,.27)
    glass = material("Indigo optic", (.018,.061,.17), .70,.10)
    fn(revision)
    objects = list(bpy.context.scene.objects)
    corners = [o.matrix_world @ Vector(v) for o in objects for v in o.bound_box]
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=str(OUT/(slug+".glb")), export_format="GLB", use_selection=True, export_apply=True)
    center = Vector([(max(v[i] for v in corners)+min(v[i] for v in corners))/2 for i in range(3)])
    bpy.ops.object.camera_add(location=center + Vector((4.5,-6.7,3.85)))
    cam = bpy.context.object
    cam.rotation_euler = (center-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.type = "ORTHO"
    rot = cam.rotation_euler.to_matrix().transposed()
    local = [rot @ (v-center) for v in corners]
    width = max(v.x for v in local)-min(v.x for v in local)
    height = max(v.y for v in local)-min(v.y for v in local)
    cam.data.ortho_scale = max(width, height*1.67)*1.16
    scene = bpy.context.scene
    scene.camera = cam
    floor = material("Studio backdrop", ground, 0,.83)
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.002))
    bpy.context.object.data.materials.append(floor)
    scene.world = bpy.data.worlds.new("Softbox studio")
    scene.world.use_nodes=True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.67,.72,.74,1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value=.64
    area("Key",(-2.5,-4.5,6.9),540,5,(1,.96,.88),center)
    area("Fill",(3,1,4),380,3,(.81,.91,1),center)
    area("Strip",(-4,3,2.5),165,3,(1,1,1),center)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 740,444,100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(OUT/(slug+".png"))
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    for options in [
        ("conveyor-1", conveyor, 1, (.39,.52,.48)),
        ("conveyor-2", conveyor, 2, (.39,.52,.48)),
        ("sensor", sensor, 1, (.54,.47,.36)),
        ("cylinder", cylinder, 1, (.43,.51,.59)),
    ]:
        make(*options)
