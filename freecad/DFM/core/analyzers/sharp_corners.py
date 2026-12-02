# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2025 Ryan Kembrey <ryan.FreeCAD@gmail.com>
# SPDX-FileNotice: Part of the DFM addon.

from typing import Any, Callable, Optional
import math

from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.TopoDS import TopoDS_Edge, TopoDS_Face, TopoDS_Shape
from OCP.TopExp import TopExp
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE
from ...core.utils.ocp_compat import TopoDS, TopTools_IndexedDataMapOfShapeListOfShape, TopTools_IndexedMapOfShape
from OCP.BRep import BRep_Tool
from OCP.BRep import BRep_Tool
from OCP.GeomLProp import GeomLProp_CLProps
from OCP.TopAbs import TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.gp import gp_Dir

from ...core.base.base_analyzer import BaseAnalyzer
from ...core.models import ProcessRequirement
from ...core.registries.analyzers_registry import register_analyzer
from ...core.utils.geometry import EdgeIndex, FaceIndex, get_face_uv_normal


@register_analyzer("SHARP_CORNER_ANALYZER")
class SharpCornersAnalyzer(BaseAnalyzer):
    relative_cost = 0.2  # ~ms per edge (see BaseAnalyzer.relative_cost)
    item_kind = "Edge"

    @property
    def name(self) -> str:
        return "Sharp Corner Analyzer"

    @property
    def analysis_type(self) -> str:
        return "SHARP_CORNER_ANALYZER"

    @property
    def requirements(self) -> set[ProcessRequirement]:
        return set()

    def resolve_prefs(self, prefs: dict) -> None:
        pass

    def iteration_count(self, shape: TopoDS_Shape) -> int:
        """Return edge count since this analyzer iterates edges, not faces."""
        edge_map = TopTools_IndexedMapOfShape()
        TopExp.MapShapes_s(shape, TopAbs_EDGE, edge_map)
        return edge_map.Extent()

    def prepare(
        self,
        shape: TopoDS_Shape,
        face_index: FaceIndex,
        edge_index: EdgeIndex,
        **kwargs: Any,
    ) -> None:
        super().prepare(shape, face_index, edge_index, **kwargs)
        self.edge_face_map = TopTools_IndexedDataMapOfShapeListOfShape()
        TopExp.MapShapesAndAncestors_s(
            shape,
            TopAbs_EDGE,
            TopAbs_FACE,
            self.edge_face_map,
        )

    def analyze(self, edge: TopoDS_Edge) -> Optional[tuple[float, bool]]:
        return self._analyze_edge(edge)

    def _analyze_edge(
        self,
        edge: TopoDS_Edge,
    ) -> Optional[tuple[float, bool]]:
        if not self.edge_face_map.Contains(edge):
            return None

        adjacent_faces = self.edge_face_map.FindFromKey(edge)
        if adjacent_faces.Size() != 2:
            return None

        if BRep_Tool.Degenerated_s(edge):
            return None

        face1 = TopoDS.Face_s(adjacent_faces.First())
        face2 = TopoDS.Face_s(adjacent_faces.Last())

        try:
            first, last = BRep_Tool.Range_s(edge)
            mid_param = (first + last) / 2.0
        except Exception:
            return None

        n1 = self._get_normal_at_edge(face1, edge, mid_param)
        n2 = self._get_normal_at_edge(face2, edge, mid_param)

        if n1 is None or n2 is None:
            return None

        angle_deg = math.degrees(n1.Angle(n2))

        concave = self.is_concave_edge(edge, face1, face2)
        if concave is None:
            return None

        return angle_deg, concave

    def _get_normal_at_edge(
        self,
        face: TopoDS_Face,
        edge: TopoDS_Edge,
        param: float,
    ) -> Optional[Any]:
        """
        Returns the face normal at the point where the edge midpoint projects
        onto the face's UV space.
        """
        try:
            pcurve = BRep_Tool.CurveOnSurface_s(edge, face, 0.0, 0.0)

            if pcurve is None:
                return None

            uv = pcurve.Value(param)

            return get_face_uv_normal(face, uv.X(), uv.Y())

        except Exception:
            return None

    def is_concave_edge(
        self, edge: TopoDS_Edge, face1: TopoDS_Face, face2: TopoDS_Face
    ) -> Optional[bool]:
        """Determines if a shared edge is concave (internal corner) using cross products."""
        try:
            adaptor = BRepAdaptor_Curve(edge)
            first = adaptor.FirstParameter()
            last = adaptor.LastParameter()
            mid_param = (first + last) / 2.0

            n1 = self._get_normal_at_edge(face1, edge, mid_param)
            n2 = self._get_normal_at_edge(face2, edge, mid_param)
            if not n1 or not n2:
                return None

            if n1.IsParallel(n2, 1e-4):
                return False

            curve_handle = BRep_Tool.Curve_s(edge, 0.0, 0.0)

            props = GeomLProp_CLProps(curve_handle, 1, 1e-6)
            props.SetParameter(mid_param)
            if not props.IsTangentDefined():
                return None

            tangent = gp_Dir(1, 0, 0)
            props.Tangent(tangent)

            exp = TopExp_Explorer(face1, TopAbs_EDGE)
            edge_in_face1 = None
            while exp.More():
                e = TopoDS.Edge_s(exp.Current())  # type: ignore
                if e.IsSame(edge):
                    edge_in_face1 = e
                    break
                exp.Next()

            if edge_in_face1 and edge_in_face1.Orientation() == TopAbs_REVERSED:
                tangent.Reverse()

            cross_norm = n1.Crossed(n2)
            return cross_norm.Dot(tangent) < 0.0

        except Exception:
            return None
