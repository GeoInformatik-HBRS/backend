import pytest

from src.use_cases.compose_report_email import ComposeReportEmailUseCase


CATEGORY = "street_damage"
DESCRIPTION = "Großes Schlagloch auf der rechten Fahrspur."
LAT = 50.7802269
LON = 7.1825404
DEPARTMENT = "technical_department"


@pytest.fixture
def compose_usecase():
    return ComposeReportEmailUseCase()


def test_compose_email_contains_report_data(compose_usecase) -> None:
    # act
    email = compose_usecase.execute(CATEGORY, DESCRIPTION, LAT, LON, DEPARTMENT)

    # assert
    assert email.to == "technical-department@example.test"
    assert email.subject == "Neue Meldung: street_damage"
    assert "Kategorie: street_damage" in email.body
    assert DESCRIPTION in email.body
    assert "Breitengrad: 50.7802269" in email.body
    assert "Längengrad: 7.1825404" in email.body
    assert "https://www.openstreetmap.org/?mlat=50.7802269&mlon=7.1825404#map=18/50.7802269/7.1825404" in email.body


@pytest.mark.parametrize("department", ["unknown_department", "", "Technical_Department"])
def test_compose_email_with_unknown_department_raises_error(compose_usecase, department) -> None:
    with pytest.raises(ValueError):
        compose_usecase.execute(CATEGORY, DESCRIPTION, LAT, LON, department)
