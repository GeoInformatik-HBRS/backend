from src.models.report import ReportRequest
from src.use_cases.category_routing import CategoryRoutingUseCase
from src.use_cases.compose_report_email import ComposeReportEmailUseCase
from src.use_cases.mail_sender import SendForwardMessageUseCase
from src.use_cases.validate_location import ValidateLocationUseCase


class UnsupportedCategoryError(Exception):
    """Raised when a report's category has no routing."""


class ProcessReportUseCase:
    def __init__(
        self,
        location_validator: ValidateLocationUseCase | None = None,
        routing: CategoryRoutingUseCase | None = None,
        composer: ComposeReportEmailUseCase | None = None,
        sender: SendForwardMessageUseCase | None = None,
    ) -> None:
        self._location_validator = location_validator or ValidateLocationUseCase()
        self._routing = routing or CategoryRoutingUseCase()
        self._composer = composer or ComposeReportEmailUseCase()
        self._sender = sender or SendForwardMessageUseCase()

    def execute(self, report: ReportRequest) -> None:
        """Check the territory, route, compose and forward one report synchronously.

        Raises LocationOutsideAreaError, UnsupportedCategoryError or ForwardingError.
        Any other exception is an internal or configuration failure.
        """
        lat, lon = report.location.lat, report.location.lon

        self._location_validator.execute(lat, lon)

        try:
            department = self._routing.execute(report.category)
        except ValueError as e:
            raise UnsupportedCategoryError(report.category) from e

        # a department without a recipient is a configuration error, not a user error
        email = self._composer.execute(report.category, report.description, lat, lon, department)

        self._sender.execute(subject=email.subject, body=email.body, to=email.to)
