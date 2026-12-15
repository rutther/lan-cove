"""Private modeling component and local-to-library delivery contract."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

from assetlibrary import modeling, model_package
from assetlibrary.web import create_app


class Modeling(unittest.TestCase):
    def setUp(self):
        base = tempfile.TemporaryDirectory()
        self.addCleanup(base.cleanup)
        self.home = Path(base.name) / '本机设置'
        self.directory = Path(base.name)

    def test_local_only(self):
        state = modeling.perform(self.home, "status")
        self.assertFalse(state["installed"])
        self.assertFalse(self.home.exists())
        task = modeling.ComponentTask(self.home)
        for body in ({"action":"build"}, {"action":"install", "package":"./portable.zip"}):
            with self.assertRaises(ValueError):
                task.request('model-change', body)
        client = create_app(self.directory / 'library').test_client()
        info = client.get('/api/v1/info').json['modeling']
        self.assertIsNone(info['local_runner'])
        self.assertEqual(info['submit'], '/api/v1/scene-import')
        for path in ('/llms.txt','/library/', info['guide']):
            with client.get(path) as response:
                self.assertEqual(response.status_code, 200)
                self.assertIn(b'kit.place' if path == info['guide'] else b'modeling', response.data)

    def test_invalid_geometry(self):
        bad = self.directory / 'bad.glb'
        bad.write_bytes(b'not glTF')
        with self.assertRaises(ValueError):
            model_package.inspect_glb(bad)

    @unittest.skipUnless(sys.platform == 'win32', 'Windows component')
    def test_bad_package_no_fallback_or_delete(self):
        bad = self.directory / 'other.zip'
        bad.write_bytes(b'not a trusted component')
        with self.assertRaisesRegex(ValueError, '校验失败'):
            modeling.perform(self.home, 'install', package=bad)
        root = Path(modeling.perform(self.home, 'status')['path'])
        root.mkdir()
        note = root / 'user.txt'
        note.write_bytes(b'keep')
        with self.assertRaisesRegex(ValueError, '发生变化'):
            modeling.perform(self.home, 'remove')
        self.assertEqual(note.read_bytes(), b'keep')
        with modeling.exclusive(root.parent), self.assertRaisesRegex(ValueError, '使用中'):
            modeling.perform(self.home, 'check')

    @unittest.skipUnless(sys.platform == 'win32' and os.getenv('LANCOVE_TEST_BLENDER_ZIP'),
                         'Set LANCOVE_TEST_BLENDER_ZIP to test the approved offline package')
    def test_real_component_delivery_and_removal(self):
        state = modeling.perform(self.home, 'install', package=os.environ['LANCOVE_TEST_BLENDER_ZIP'])
        self.assertTrue(state['installed'])
        check = modeling.perform(self.home, 'check')
        self.assertEqual(check['runtime']['version'], modeling.VERSION)
        script = self.directory / '模型.py'
        script.write_text("""import bpy
def build(kit):
    kit.title, kit.group, kit.notes = '装配验证', '验收', '示意尺寸'
    mesh = kit.lathe('轴', [(.1,0),(.1,.5)], bpy.data.materials.new('钢'))
    kit.part('shaft', '轴', [mesh])
    kit.place('shaft','a','左轴')
    kit.place('shaft','b','右轴',(1,2,3),90)
    kit.assembly('rotor','转子',['a','b'])
""", encoding='utf8')
        out = self.directory / '装配'
        receipt = modeling.perform(self.home, 'build', recipe=script, output=out)
        with self.assertRaisesRegex(ValueError, '保留已有工程'):
            modeling.perform(self.home, 'build', recipe=script, output=out)
        self.assertFalse(modeling.perform(self.home, 'remove')['installed'])
        package = out / 'scene.zip'
        self.assertEqual(receipt['instances'], 2)
        with zipfile.ZipFile(package) as z:
            self.assertNotIn('recipe.py', z.namelist())
            self.assertEqual(len([p for p in z.namelist() if p.endswith('.glb')]), 1)
        client = create_app(self.directory / 'library').test_client()
        def submit():
            with package.open('rb') as f:
                response = client.post('/api/v1/scene-import',
                    data={'file':(f,'scene.zip'), 'plan':json.dumps(receipt['plan'])},
                    headers={'X-Library-Request':'1','Idempotency-Key':receipt['archive']})
                self.assertEqual(response.status_code, 201, response.json)
                return response.json
        first = submit()
        self.assertEqual(first, submit())
        self.assertEqual(len(first['assets']), 1)
        scene = client.get('/api/v1/assets/'+first['scenes'][0]['id']).json['versions'][0]
        files = {f['name']: f['ordinal'] for f in scene['files']}
        self.assertIn('assembly.blend',files)
        self.assertIn('cover.png',files)
        with client.get('/api/v1/versions/'+scene['id']+'/cover') as cover:
            self.assertEqual(cover.mimetype, 'image/png')
            self.assertEqual(cover.data, (out / 'cover.png').read_bytes())
        with client.get('/api/v1/versions/'+scene['id']+'/files/'+str(files['scene.json'])) as response:
            data = json.loads(response.data)
        a,b = data['instances']
        self.assertEqual(data['assemblies'][0]['members'], ['a','b'])
        self.assertEqual(a['asset'], first['assets'][0]['id'])
        self.assertEqual(a['version'], b['version'])
        self.assertEqual(b['position'],[1,3,-2])
        self.assertEqual(b['rotation'],[0,90,0])
