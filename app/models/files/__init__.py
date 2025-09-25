from pydantic import BaseModel
from typing import Optional

class FileResponseModel(BaseModel):
    id: Optional[str]
    name: Optional[str]
    userid: Optional[str]
    file_path: Optional[str]
    last_modified: Optional[str]

