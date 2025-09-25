from typing import TypedDict, Literal, Dict, List, Callable, Any

class ToolParameterProperty(TypedDict):
    type: Literal["string", "number", "boolean", "object", "array"]
    description: str

class ToolParameters(TypedDict):
    type: str
    properties: Dict[str, ToolParameterProperty]
    required: List[str]

class ToolFunctionSchema(TypedDict):
    name: str
    description: str
    parameters: ToolParameters
    function: Callable  # Adjust the signature if needed

