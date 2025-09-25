from enum import Enum
from typing import Optional, List

from pydantic import BaseModel

from repository.conversation.models.conversation import Conversation
from repository.users.models.user import User


class AudioReportType(Enum):
    DETAILED_CLINICAL_REPORT = "detailed_clinical_report"
    CLINICAL_DIAGNOSIS_SUMMARY = "clinical_diagnosis_summary"


class ConversationRequest(BaseModel):
    """Base class for all conversation requests"""
    query: str
    files: List[str] = []
    audio: str = None
    conversation_id: Optional[str] = None


class AudioConversationRequest(ConversationRequest):
    audio_report_type: Optional[AudioReportType] = AudioReportType.CLINICAL_DIAGNOSIS_SUMMARY



class ConversationContext(BaseModel):
    conversation: Optional[Conversation]
    user: User
