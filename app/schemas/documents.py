from pydantic import BaseModel


class DocumentAnalysisResponse(BaseModel):
    filename: str
    file_type: str
    answer: str
    status: str
