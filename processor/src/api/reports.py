import logging

from fastapi import APIRouter, HTTPException

from src.models.report import ReportRequest
from src.use_cases.mail_sender import ForwardingError
from src.use_cases.process_report import ProcessReportUseCase, UnsupportedCategoryError
from src.use_cases.validate_location import LocationOutsideAreaError

router = APIRouter()
logger = logging.getLogger(__name__)
usecase = ProcessReportUseCase()

OUTSIDE_AREA_DETAIL = "Der gewählte Standort liegt außerhalb von Sankt Augustin."
FORWARDING_FAILED_DETAIL = "Die Meldung konnte nicht weitergeleitet werden."


@router.post("/reports", status_code=204)
def reports(request: ReportRequest) -> None:
    """Process a report synchronously.

    Responds 204 after forwarding, 400 (unsupported category or outside the
    supported area), 422 (invalid input) or 503 (forwarding failed). Other
    failures are internal errors (500).
    """
    try:
        usecase.execute(request)
    except LocationOutsideAreaError:
        logger.warning("Rejected report: location outside supported area")
        raise HTTPException(status_code=400, detail=OUTSIDE_AREA_DETAIL)
    except UnsupportedCategoryError:
        logger.warning("Rejected report: unsupported category=%r", request.category)
        raise HTTPException(status_code=400, detail="Unsupported category")
    except ForwardingError as e:
        logger.error("Report forwarding failed: %s", type(e.__cause__).__name__)
        raise HTTPException(status_code=503, detail=FORWARDING_FAILED_DETAIL)
    logger.info("Report processed: category=%s", request.category)
