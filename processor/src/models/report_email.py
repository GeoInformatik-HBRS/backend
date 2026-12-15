from pydantic import BaseModel


class ReportEmail(BaseModel):
    """An email for forwarding a report to a department"""
    to: str
    subject: str
    body: str
