from typing import TypedDict, List, Optional
from datetime import datetime

class FileInfo(TypedDict):
    id: str
    name: str
    size: int
    created_at: datetime
    updated_at: datetime

class FileUploadResponse(TypedDict):
    file_id: str
    name: str
    status: str
    message: str

class FileDeleteResponse(TypedDict):
    status: str
    message: str

class ProcessedFileSection(TypedDict):
    id: str
    name: str
    content: str
    status: str
    description: Optional[str]

class ProcessFileResponse(TypedDict):
    file_id: str
    sections: List[ProcessedFileSection]
    conversation_id: str

class PDFGenerationResponse(TypedDict):
    pdf_url: str
    status: str