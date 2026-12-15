from pydantic import BaseModel, Field, field_validator


class Location(BaseModel):
    """A WGS84 (EPSG:4326) point"""
    lat: float = Field(ge=-90, le=90, allow_inf_nan=False)
    lon: float = Field(ge=-180, le=180, allow_inf_nan=False)


class ReportRequest(BaseModel):
    """A citizen's defect report"""
    category: str
    description: str
    location: Location

    @field_validator("description")
    @classmethod
    def clean_description(cls, desc: str) -> str:
        desc = desc.strip()
        if not 1 <= len(desc) <= 1000:
            raise ValueError("description must be between 1 and 1000 characters.")
        return desc
