# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2025 Ryan Kembrey <ryan.FreeCAD@gmail.com>
# SPDX-FileNotice: Part of the DFM addon.

import FreeCAD  # type: ignore
import FreeCADGui as Gui  # type: ignore
import Part  # type: ignore

from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.BRep import BRep_Tool
from OCP.GeomLProp import GeomLProp_SLProps
from ..core.utils.ocp_compat import TopoDS

from ..core.utils.geometry import get_face_uv_center
from ..core.utils.conversion import freecad_to_ocp


class TaskShowNormals:
    def __init__(self):
        self.debug_show_normals(Gui.Selection.getSelection()[0], length=10.0)

    def debug_show_normals(self, doc_object, length=5.0):
        """
        Creates an object in the tree showing the
        calculated normal for every face on the target object.
        """
        shape = freecad_to_ocp(doc_object.Shape)
        explorer = TopExp_Explorer(shape, TopAbs_FACE)  # type: ignore

        debug_lines = []

        while explorer.More():
            face = TopoDS.Face_s(explorer.Current())

            u, v = get_face_uv_center(face)

            surface = BRep_Tool.Surface_s(face)
            props = GeomLProp_SLProps(surface, u, v, 1, 1e-6)

            if props.IsNormalDefined():
                pnt = props.Value()
                norm = props.Normal()

                if not face.Location().IsIdentity():
                    pnt.Transform(face.Location().Transformation())
                    norm.Transform(face.Location().Transformation())

                if face.Orientation() == TopAbs_REVERSED:
                    norm.Reverse()

                v1 = FreeCAD.Vector(pnt.X(), pnt.Y(), pnt.Z())
                v2 = FreeCAD.Vector(
                    pnt.X() + norm.X() * length,
                    pnt.Y() + norm.Y() * length,
                    pnt.Z() + norm.Z() * length,
                )

                line = Part.makeLine(v1, v2)
                debug_lines.append(line)

            explorer.Next()

        if debug_lines:
            comp = Part.makeCompound(debug_lines)
            obj = FreeCAD.ActiveDocument.addObject("Part::Feature", "Debug_Normals")
            obj.Shape = comp
            obj.ViewObject.ShapeColor = (1.0, 0.0, 0.0)
            obj.ViewObject.LineWidth = 2.0
            FreeCAD.ActiveDocument.recompute()
            print(f"Created debug object with {len(debug_lines)} normals.")
        else:
            print("No faces found.")


class DfmAnalysisCommand:
    def GetResources(self):
        return {
            "Pixmap": "",
            "MenuText": "Show Normals",
            "ToolTip": "Displays lines overlaid over the selected shape, indicating the normal direction of each face.",
        }

    def Activated(self):
        TaskShowNormals()

    def IsActive(self):
        return True


if FreeCAD.GuiUp:
    Gui.addCommand("DFM_ShowNormals", DfmAnalysisCommand())
