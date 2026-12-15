import logging

from fastapi import APIRouter, HTTPException

from src.use_cases.category_routing import CategoryRoutingUseCase
from src.use_cases.compose_report_email import ComposeReportEmailUseCase
from src.use_cases.mail_sender import SendForwardMessageUseCase, ForwardingError
from src.models.report import ReportRequest

router = APIRouter()
logger = logging.getLogger(__name__)
categoryrouting_uc = CategoryRoutingUseCase()
compose_uc = ComposeReportEmailUseCase()
send_uc = SendForwardMessageUseCase()


@router.post("/reports", status_code=204)
def reports(request: ReportRequest) -> None:
    """Route, compose and send a report; respond 204, 400 (unknown), 422 (invalid) or 503 (forwarding failed)."""
    try:
        # use CategoryRoutingUseCase to get department
        department = categoryrouting_uc.execute(request.category)
    except ValueError:
        # raise 400 exception
        logger.warning("Rejected report: unsupported category=%r", request.category)
        raise HTTPException(status_code=400, detail="Unsupported category")
    logger.info("Report routed: category=%s department=%s", request.category, department)

    # compose email from report data
    email = compose_uc.execute(
        request.category,
        request.description,
        request.location.lat,
        request.location.lon,
        department,
    )

    # send email, 503 when fail
    try:
        send_uc.execute(email.subject, email.body, email.to)
    except ForwardingError:
        logger.exception("Forwarding failed: category=%s department=%s", request.category, department)
        raise HTTPException(status_code=503, detail="Forwarding failed")
    logger.info("Report forwarded: category=%s department=%s", request.category, department)
