import json
from pathlib import Path

from src.models.report_email import ReportEmail

PATH_TO_RECIPIENTS = Path(__file__).resolve().parent.parent / "data" / "department_recipients.json"
PATH_TO_TEMPLATE = Path(__file__).resolve().parent.parent / "templates" / "report_email.txt"

# coordinates are WGS84 (EPSG:4326), same as OpenStreetMap, so no transformation needed
# mlat is for the location, after # is for zoom and centering
OSM_LINK = "https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=18/{lat}/{lon}"


class ComposeReportEmailUseCase:
    def __init__(self) -> None:
        # load recipients (department -> email address)
        with open(PATH_TO_RECIPIENTS, encoding="utf-8") as f:
            self._recipients = json.load(f)

        # load email template
        with open(PATH_TO_TEMPLATE, encoding="utf-8") as f:
            self._template = f.read()

    def execute(self, category: str, description: str, lat: float, lon: float, department: str) -> ReportEmail:
        """Method that takes a mail template and fills it with report information"""
        if department not in self._recipients:
            raise ValueError(f"Department '{department}' not found in data.")

        # fill template with report data
        osm_link = OSM_LINK.format(lat=lat, lon=lon)
        body = self._template.format(
            category=category,
            description=description,
            lat=lat,
            lon=lon,
            osm_link=osm_link,
        )

        return ReportEmail(
            to=self._recipients[department],
            subject=f"Neue Meldung: {category}",
            body=body,
        )
