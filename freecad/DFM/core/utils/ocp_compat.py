# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileNotice: Part of the DFM addon.

"""The OCP names the workbench uses whose spelling differs between OCP 7.8 and OCP 8.

Import these from here instead of from OCP. Pure OCP (no FreeCAD), so recognition may use it.
"""

from OCP.TopoDS import TopoDS as _TopoDS

try:
    # OCP 8 binds the TopTools collections as NCollection templates.
    from OCP.collections import (
        IndexedDataMap_TopoDS_Shape_List_TopoDS_Shape_TopTools_ShapeMapHasher as TopTools_IndexedDataMapOfShapeListOfShape,
        IndexedMap_TopoDS_Shape_TopTools_ShapeMapHasher as TopTools_IndexedMapOfShape,
        List_TopoDS_Shape as TopTools_ListOfShape,
    )
except ImportError:
    from OCP.TopTools import (
        TopTools_IndexedDataMapOfShapeListOfShape,
        TopTools_IndexedMapOfShape,
        TopTools_ListOfShape,
    )

try:
    # Kept first so OCP 7.8 classifies points exactly as before. OCCT 8 removed it;
    # IntTools_FClass2d takes the same (face, tolerance) and Perform(gp_Pnt2d).
    from OCP.BRepTopAdaptor import BRepTopAdaptor_FClass2d as FClass2d
except ImportError:
    from OCP.IntTools import IntTools_FClass2d as FClass2d


class _Statics:
    """A static-method holder answering to both OCP 7's ``Name_s`` and OCP 8's ``Name``."""

    def __init__(self, holder):
        self._holder = holder

    def __getattr__(self, name):
        bare = name[:-2] if name.endswith("_s") else name
        for candidate in (bare, bare + "_s"):
            method = getattr(self._holder, candidate, None)
            if method is not None:
                setattr(self, name, method)  # later lookups skip __getattr__
                return method
        raise AttributeError(name)


# OCP 8 turned the TopoDS class into a module of plain functions (TopoDS.Face).
TopoDS = _Statics(_TopoDS)


def bbox_get(box):
    """``box.Get()``: (xmin, ymin, zmin, xmax, ymax, zmax), gap included; raises on a void box.

    OCP 8 can't convert the return value of ``Bnd_Box.Get()``.
    """
    lo, hi = box.CornerMin(), box.CornerMax()
    return lo.X(), lo.Y(), lo.Z(), hi.X(), hi.Y(), hi.Z()
