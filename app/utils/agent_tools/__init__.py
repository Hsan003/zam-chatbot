from typing import Optional
from utils.agent_tools.tools import serper_search
from repository.users.models.user import User
from services.files import FilesVaultService
from utils.agent_tools.types import ToolFunctionSchema


class AgentTools:
    """Centralized management of agent tools configuration"""

    @staticmethod
    def get_sanitize_tool()->ToolFunctionSchema:
        return {
            "name": "sanitize_string",
            "description": "Normalize a string by removing non-ASCII characters and replacing spaces with underscores",
            "parameters": {
                "type": "object",
                "properties": {
                    "input_str": {"type": "string", "description": "The string to sanitize"}
                },
                "required": ["input_str"]
            },
            "function": FilesVaultService.sanitize_string
        }

    @staticmethod
    def get_retrieve_text_tool(user: User, filter_user_id: Optional[str] = None)->ToolFunctionSchema:
        return {
            "name": "retrieve_text",
            "description": "Retrieve relevant text chunks from stored documents based on a query",
            "parameters": {
                "type": "object",
                "properties": {
                    "query_text": {"type": "string", "description": "The query text to search for"},
                    "categories_search": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional list of categories to search in"
                    },
                    "top_k": {
                        "type": "integer",
                        "description": "Number of results to return"
                    }
                },
                "required": ["query_text"]
            },
            "function": lambda context,**kwargs: {
                "text": FilesVaultService.retrieve_text(
                    query_text=kwargs["query_text"],
                    user=user,
                    score_threshold=0.3,
                    top_k=kwargs.get("top_k", 100),
                    filter_user_id= filter_user_id
                ).get("text", ""),
                "error": None
            }
        }
    @staticmethod
    def get_retrieve_doc_tool(user: User, template_id: Optional[str] = None, filter_user_id: Optional[str] = None)->ToolFunctionSchema:
        return {
            "name": "retrieve_text",
            "description": "Retrieve relevant text chunks from stored documents based on a query using user's document vault",
            "parameters": {
                "type": "object",
                "properties": {
                    "query_text": {"type": "string", "description": "The query text to search for"},
                    "categories_search": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional list of categories to search in"
                    },
                    "top_k": {
                        "type": "integer",
                        "description": "Number of results to return"
                    }
                },
                "required": ["query_text"]
            },
            "function": lambda **kwargs: {
                "text": FilesVaultService.retrieve_text(
                    query_text=kwargs["query_text"],
                    user=user,
                    score_threshold=0.3,
                    top_k=kwargs.get("top_k", 100),
                    template_id=template_id,
                    filter_user_id=filter_user_id
                ).get("text", ""),
                "file_names": FilesVaultService.retrieve_text(
                    query_text=kwargs["query_text"],
                    user=user,
                    score_threshold=0.3,
                    top_k=kwargs.get("top_k", 100),
                    template_id=template_id,
                    filter_user_id=filter_user_id
                ).get("file_names", []),
                "error": None
            }
        }
    
    @staticmethod
    def get_list_files_tool(user: User)->ToolFunctionSchema:
        return {
            "name": "list_files",
            "description": "List all files stored for a specific user",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            },
            "function": lambda **kwargs: {
                "files": [
                    {
                        "name": str(file.get("name", "")),
                        "file_type": str(file.get("file_type", "")),
                        "size": str(file.get("size", "")),
                        "created_at": file.get("created_at").timestamp() if file.get("created_at") else None,
                        "updated_at": file.get("updated_at").timestamp() if file.get("updated_at") else None,
                        "is_template": bool(file.get("is_template", False))
                    }
                    for file in FilesVaultService.list_files(user).get("files", [])
                ],
                "error": None
            }
        }
    
   
    @staticmethod
    def get_web_search_tool():
        return {
            "name": "web_search",
            "function": lambda context, query: {"results": serper_search(query)},
            "description": "Search the web for information",
            "parameters": {
                "type": "object",   
                "properties": {
                    "query": {"type": "string", "description": "The query to search for"}
                },
                "required": ["query"]
            }
        }
    TOOL_MAP = {
        "web_search": lambda user: AgentTools.get_web_search_tool(),
        "retrieve": lambda user: AgentTools.get_retrieve_text_tool(user=user, filter_user_id=user.id),
        "sanitize": lambda user: AgentTools.get_sanitize_tool(),
    }