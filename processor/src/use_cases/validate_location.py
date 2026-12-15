import json
import math
from pathlib import Path

PATH_TO_BOUNDARY = Path(__file__).resolve().parent.parent / "data" / "sankt_augustin_boundary.geojson"

# Tolerance in degrees for "on the boundary" (about 1 mm); the stored
# coordinates are rounded to 7 decimal places (about 1 cm).
EPSILON = 1e-8


class LocationOutsideAreaError(Exception):
    """Raised when a location lies outside the supported territory."""


class ValidateLocationUseCase:
    def __init__(self, boundary_path: Path = PATH_TO_BOUNDARY) -> None:
        # load the supported territory; raises on a missing or invalid file,
        # so the check can never silently accept every point
        with open(boundary_path, encoding="utf-8") as f:
            self._polygons = _load_polygons(json.load(f))

    def execute(self, lat: float, lon: float) -> None:
        """Raise LocationOutsideAreaError unless the point is inside or on the boundary."""
        # GeoJSON stores coordinates as (lon, lat)
        if not any(_polygon_covers(polygon, lon, lat) for polygon in self._polygons):
            raise LocationOutsideAreaError("Location is outside the supported area.")


def _load_polygons(geojson: dict) -> list[list[list[tuple[float, float]]]]:
    """Return a list of polygons; each polygon is [outer ring, *holes] of (lon, lat) points."""
    if geojson.get("type") == "FeatureCollection":
        geometries = [feature["geometry"] for feature in geojson["features"]]
    elif geojson.get("type") == "Feature":
        geometries = [geojson["geometry"]]
    else:
        geometries = [geojson]

    polygons = []
    for geometry in geometries:
        if geometry["type"] == "Polygon":
            polygons.append(geometry["coordinates"])
        elif geometry["type"] == "MultiPolygon":
            polygons.extend(geometry["coordinates"])
        else:
            raise ValueError(f"Unsupported boundary geometry type: {geometry['type']}")

    result = []
    for polygon in polygons:
        rings = []
        for ring in polygon:
            points = [(float(x), float(y)) for x, y, *_ in ring]
            if len(points) < 4 or points[0] != points[-1]:
                raise ValueError("Boundary ring must be closed and have at least 4 points.")
            if not all(math.isfinite(v) for point in points for v in point):
                raise ValueError("Boundary coordinates must be finite.")
            rings.append(points)
        if not rings:
            raise ValueError("Boundary polygon has no rings.")
        result.append(rings)

    if not result:
        raise ValueError("Boundary contains no polygons.")
    return result


def _polygon_covers(rings: list[list[tuple[float, float]]], x: float, y: float) -> bool:
    """True if (x, y) is inside the outer ring and not strictly inside a hole."""
    outer, holes = rings[0], rings[1:]
    if _on_ring(outer, x, y):
        return True
    if not _inside_ring(outer, x, y):
        return False
    for hole in holes:
        if _on_ring(hole, x, y):
            return True
        if _inside_ring(hole, x, y):
            return False
    return True


def _inside_ring(ring: list[tuple[float, float]], x: float, y: float) -> bool:
    """Ray casting (even-odd rule)."""
    inside = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
        if (y1 > y) != (y2 > y):
            x_cross = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < x_cross:
                inside = not inside
    return inside


def _on_ring(ring: list[tuple[float, float]], x: float, y: float) -> bool:
    for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
        if (min(x1, x2) - EPSILON <= x <= max(x1, x2) + EPSILON
                and min(y1, y2) - EPSILON <= y <= max(y1, y2) + EPSILON):
            cross = (x2 - x1) * (y - y1) - (y2 - y1) * (x - x1)
            length = math.hypot(x2 - x1, y2 - y1)
            if length == 0:
                if math.hypot(x - x1, y - y1) <= EPSILON:
                    return True
            elif abs(cross) / length <= EPSILON:
                return True
    return False
