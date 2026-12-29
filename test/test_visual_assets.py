#!/usr/bin/env python3
"""Validate the selected FS150 viewer resources and frame contract."""

from __future__ import annotations

import struct
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


PACKAGE = Path(__file__).resolve().parents[1]


def element_by_name(root: ET.Element, tag: str, name: str) -> ET.Element:
    element = root.find(f"./{tag}[@name='{name}']")
    if element is None:
        raise AssertionError(f"missing {tag} {name}")
    return element


class Fs150VisualAssetsTest(unittest.TestCase):
    def test_default_viewer_keeps_reference_frame_origins(self) -> None:
        root = ET.parse(PACKAGE / "urdf/fs150_visual.urdf").getroot()
        sdf = ET.parse(PACKAGE / "models/fs150_photo/model.sdf").getroot().find("model")
        for name in ("base_link", "rotor_0", "rotor_1", "rotor_2", "rotor_3"):
            link = element_by_name(root, "link", name)
            self.assertEqual(link.find("visual/geometry/mesh").attrib["filename"],
                f"package://fs150_description/models/fs150_lod10k/meshes/{name}.dae")
            self.assertIsNone(link.find("visual/material"))
            if name != "base_link":
                joint = element_by_name(root, "joint", name+"_joint")
                pose = list(map(float, sdf.find(f"link[@name='{name}']/pose").text.split()))
                for a, b in zip(map(float,joint.find("origin").get("xyz").split()),pose[:3]):
                    self.assertAlmostEqual(a,b,places=9)
        self.assertEqual(len(root.findall("link")),8)

    def test_viewer_stl_preserves_every_gazebo_propeller_face(self) -> None:
        for direction in ("ccw", "cw"):
            dae = ET.parse(PACKAGE / "meshes" / f"iris_prop_{direction}.dae").getroot()
            polylist = dae.find(".//{http://www.collada.org/2005/11/COLLADASchema}polylist")
            self.assertIsNotNone(polylist)

            stl = (PACKAGE / "meshes" / f"iris_prop_{direction}.stl").read_bytes()
            self.assertGreaterEqual(len(stl), 84)
            triangle_count = struct.unpack("<I", stl[80:84])[0]
            self.assertEqual(len(stl), 84 + triangle_count * 50)
            self.assertEqual(triangle_count, int(polylist.attrib["count"]))

    def test_mesh_references_resolve_inside_this_package(self) -> None:
        root = ET.parse(PACKAGE / "urdf" / "fs150_visual.urdf").getroot()
        prefix = "package://fs150_description/"
        referenced = set()
        for mesh in root.findall(".//mesh"):
            filename = mesh.attrib["filename"]
            self.assertTrue(filename.startswith(prefix), filename)
            relative = filename[len(prefix) :]
            self.assertFalse(Path(relative).is_absolute(), relative)
            self.assertNotIn("..", Path(relative).parts)
            self.assertTrue((PACKAGE / relative).is_file(), relative)
            referenced.add(relative)

        self.assertEqual(referenced, {
            f"models/fs150_lod10k/meshes/{name}.dae"
            for name in ("base_link", "rotor_0", "rotor_1", "rotor_2", "rotor_3")
        })

    def test_package_remains_visual_only(self) -> None:
        root = ET.parse(PACKAGE / "urdf" / "fs150_visual.urdf").getroot()
        self.assertGreater(len(root.findall(".//visual")), 0)
        for forbidden in (
            "collision",
            "inertial",
            "transmission",
            "gazebo",
            "plugin",
        ):
            self.assertEqual(root.findall(f".//{forbidden}"), [], forbidden)
        for joint in root.findall("joint"):
            self.assertEqual(joint.attrib["type"], "fixed", joint.attrib["name"])


if __name__ == "__main__":
    unittest.main()
