import json

import pytest

from src.use_cases.validate_location import (
    PATH_TO_BOUNDARY,
    LocationOutsideAreaError,
    ValidateLocationUseCase,
)


@pytest.fixture(scope="module")
def validator():
    return ValidateLocationUseCase()


@pytest.fixture(scope="module")
def boundary_ring():
    with open(PATH_TO_BOUNDARY, encoding="utf-8") as f:
        geojson = json.load(f)
    return geojson["features"][0]["geometry"]["coordinates"][0]


def test_boundary_file_is_sankt_augustin(boundary_ring) -> None:
    with open(PATH_TO_BOUNDARY, encoding="utf-8") as f:
        feature = json.load(f)["features"][0]

    assert feature["properties"]["name"] == "Sankt Augustin"
    assert feature["properties"]["ags"] == "05382056"
    assert feature["geometry"]["type"] == "Polygon"
    assert boundary_ring[0] == boundary_ring[-1]
    # GeoJSON order is (lon, lat): longitudes around 7.1-7.3, latitudes around 50.7-50.9
    assert all(7.0 < lon < 7.4 and 50.6 < lat < 50.9 for lon, lat in boundary_ring)


@pytest.mark.parametrize(
    "lat, lon",
    [
        (50.7802269, 7.1825404),  # H-BRS campus, Grantham-Allee 20, 53757 Sankt Augustin
        (50.77, 7.18),  # example coordinate of the API contract
    ],
    ids=["hbrs_campus", "api_example"],
)
def test_point_inside_is_accepted(validator, lat, lon) -> None:
    validator.execute(lat, lon)


@pytest.mark.parametrize(
    "lat, lon",
    [
        (50.7343, 7.0997),  # Bonn, Münsterplatz
        (50.9413, 6.9583),  # Köln, Dom
        (7.1825404, 50.7802269),  # H-BRS campus with lat/lon swapped
        (0.0, 0.0),
    ],
    ids=["bonn", "koeln", "swapped_lat_lon", "null_island"],
)
def test_point_outside_is_rejected(validator, lat, lon) -> None:
    with pytest.raises(LocationOutsideAreaError):
        validator.execute(lat, lon)


def test_boundary_vertex_is_accepted(validator, boundary_ring) -> None:
    lon, lat = boundary_ring[0]

    validator.execute(lat, lon)


def test_point_on_boundary_edge_is_accepted(validator, boundary_ring) -> None:
    (lon1, lat1), (lon2, lat2) = boundary_ring[100], boundary_ring[101]

    validator.execute((lat1 + lat2) / 2, (lon1 + lon2) / 2)


def _square(x0, y0, size):
    return [[x0, y0], [x0 + size, y0], [x0 + size, y0 + size], [x0, y0 + size], [x0, y0]]


def test_multipolygon_with_hole(tmp_path) -> None:
    # two parts; the first one has a hole from (2, 2) to (4, 4)
    geometry = {
        "type": "MultiPolygon",
        "coordinates": [
            [_square(0, 0, 6), _square(2, 2, 2)],
            [_square(10, 10, 1)],
        ],
    }
    path = tmp_path / "boundary.geojson"
    path.write_text(json.dumps({"type": "Feature", "properties": {}, "geometry": geometry}))
    validator = ValidateLocationUseCase(path)

    validator.execute(lat=1, lon=1)  # first part
    validator.execute(lat=10.5, lon=10.5)  # second part
    validator.execute(lat=2, lon=3)  # on the hole's edge
    with pytest.raises(LocationOutsideAreaError):
        validator.execute(lat=3, lon=3)  # inside the hole
    with pytest.raises(LocationOutsideAreaError):
        validator.execute(lat=8, lon=8)  # between the parts


def test_missing_boundary_file_fails(tmp_path) -> None:
    with pytest.raises(FileNotFoundError):
        ValidateLocationUseCase(tmp_path / "missing.geojson")


@pytest.mark.parametrize(
    "content",
    [
        "not json",
        json.dumps({"type": "FeatureCollection", "features": []}),
        json.dumps({"type": "Point", "coordinates": [7.18, 50.78]}),
        json.dumps({"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1]]]}),
    ],
    ids=["invalid_json", "no_features", "point", "open_ring"],
)
def test_invalid_boundary_file_fails(tmp_path, content) -> None:
    path = tmp_path / "boundary.geojson"
    path.write_text(content)

    with pytest.raises(ValueError):
        ValidateLocationUseCase(path)
