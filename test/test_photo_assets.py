#!/usr/bin/env python3
"""Validate the exported physical FS150: scale, origins, meshes and inertia."""
import json
import math
import struct
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

PKG = Path(__file__).resolve().parents[1]
NS = {'c': 'http://www.collada.org/2005/11/COLLADASchema'}


def xyz(text):
    return tuple(map(float, text.split()))


def dae_vertices(path):
    root = ET.parse(path).getroot()
    for source in root.findall('.//c:source', NS):
        if source.attrib['id'].endswith('-positions'):
            values = xyz(source.find('c:float_array', NS).text)
            return root, list(zip(values[0::3], values[1::3], values[2::3]))
    raise AssertionError(f'No mesh positions in {path}')


class PhotoAssetsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.params = json.loads((PKG/'modeling/fs150_parameters.json').read_text())
        cls.report = json.loads((PKG/'modeling/geometry_report.json').read_text())
        cls.robot = ET.parse(PKG/'urdf/fs150_photo.urdf').getroot()
        cls.sdf = ET.parse(PKG/'models/fs150_photo/model.sdf').getroot().find('model')

    def test_urdf_and_sdf_use_same_rotor_origins_and_si_scale(self):
        origins = []
        for i in range(4):
            name = f'rotor_{i}'
            joint = self.robot.find(f'joint[@name="{name}_joint"]')
            self.assertEqual(joint.attrib['type'], 'continuous')
            self.assertEqual(xyz(joint.find('axis').attrib['xyz']), (0,0,1))
            origin = xyz(joint.find('origin').attrib['xyz'])
            origins.append(origin)
            pose = xyz(self.sdf.find(f'link[@name="{name}"]/pose').text)
            for a,b in zip(origin, pose[:3]):
                self.assertAlmostEqual(a,b,places=9)
            dae, vertices = dae_vertices(PKG/f'models/fs150_photo/meshes/{name}.dae')
            self.assertEqual(dae.find('c:asset/c:up_axis',NS).text,'Z_UP')
            self.assertEqual(float(dae.find('c:asset/c:unit',NS).attrib['meter']),1)
            radius=max(math.hypot(v[0],v[1]) for v in vertices)
            self.assertAlmostEqual(radius*2,self.params['propeller_diameter_m'],places=6)
            self.assertLess(max(abs(v[2]) for v in vertices),.005)
        self.assertAlmostEqual(math.dist(origins[0],origins[1]),self.params['motor_diagonal_m'],places=7)

    def test_materials_references_and_nondegenerate_meshes(self):
        for visual in self.robot.findall('.//visual/geometry/mesh'):
            prefix='package://fs150_description/'
            self.assertTrue(visual.attrib['filename'].startswith(prefix))
            path=PKG/visual.attrib['filename'][len(prefix):]
            self.assertTrue(path.is_file())
            self.assertEqual(visual.attrib['scale'],'1 1 1')
            dae,vertices=dae_vertices(path)
            mats={m.attrib['id'] for m in dae.findall('c:library_materials/c:material',NS)}
            self.assertTrue(mats)
            self.assertEqual(dae.findall('.//c:image',NS),[])
            for ts in dae.findall('.//c:triangles',NS):
                self.assertIn(ts.attrib['material'],mats)
                indices=list(map(int,ts.find('c:p',NS).text.split()))
                self.assertEqual(len(indices),int(ts.attrib['count'])*6)
                for i in range(0,len(indices),6):
                    a,b,c=(vertices[indices[i+j]] for j in (0,2,4))
                    u=[b[k]-a[k] for k in range(3)]
                    v=[c[k]-a[k] for k in range(3)]
                    cross=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
                    self.assertGreater(sum(t*t for t in cross),1e-25)

    def test_inertias_are_physical_and_masses_agree(self):
        total=0
        for link in self.sdf.findall('link'):
            inertial=link.find('inertial')
            mass=float(inertial.find('mass').text)
            self.assertGreater(mass,0)
            total+=mass
            diag=[float(inertial.find('inertia/'+axis).text) for axis in ('ixx','iyy','izz')]
            for value in diag:
                self.assertGreater(value,0)
                self.assertLessEqual(2*value,sum(diag)+1e-12)
            urdf_inertial=self.robot.find(f'link[@name="{link.attrib["name"]}"]/inertial')
            self.assertAlmostEqual(mass,float(urdf_inertial.find('mass').attrib['value']))
        self.assertAlmostEqual(total,self.params['nominal_total_mass_kg'])
        self.assertFalse(self.sdf.findall('.//plugin'))

    def test_collada_and_gltf_decode_to_same_base_colors(self):
        colors=json.loads((PKG/'test/material_colors.json').read_text())
        palette=json.loads((PKG/'modeling/material_palette.json').read_text())['materials']
        for path in (PKG/'models/fs150_photo/meshes').glob('*.dae'):
            dae=ET.parse(path).getroot()
            for effect in dae.findall('c:library_effects/c:effect',NS):
                name=effect.attrib['id'][:-len('-effect')]
                encoded=xyz(effect.find('.//c:diffuse/c:color',NS).text)[:3]
                for a,b,c in zip(encoded,colors[name],palette[name]['base_color_linear']):
                    decoded=a/12.92 if a<=.04045 else ((a+.055)/1.055)**2.4
                    self.assertAlmostEqual(decoded,b,places=6)
                    self.assertAlmostEqual(decoded,c,places=6)
        # A linear 18% grey must not become an sRGB 18% (almost black) literal.
        self.assertAlmostEqual(palette['graphite_polymer']['base_color_srgb'][1],.46135613,places=6)

    def test_full_turn_clearance_report_and_fixed_viewer(self):
        self.assertEqual(self.report['parameters'],self.params)
        self.assertTrue(self.report['clearance_pass'])
        self.assertEqual(len(self.report['guard_pair_intersections']),6)
        self.assertFalse(any(self.report['guard_pair_intersections'].values()))
        self.assertLess(self.report['total_triangles'],60000)
        self.assertEqual(len(self.report['rotor_clearances']),4)
        for item in self.report['rotor_clearances']:
            self.assertGreater(item['stationary_gap_m'],.0005)
            self.assertGreater(item['other_rotor_gap_m'],.0005)
        root=ET.parse(PKG/'urdf/fs150_photo_visual.urdf').getroot()
        self.assertTrue(all(j.attrib['type']=='fixed' for j in root.findall('joint')))
        self.assertFalse(root.findall('.//inertial'))
        self.assertFalse(root.findall('.//collision'))


if __name__=='__main__':
    unittest.main()
