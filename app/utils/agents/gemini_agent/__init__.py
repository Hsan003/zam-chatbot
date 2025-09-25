from core.config import get_config
from schemas.conversations import ConversationContext

config = get_config()
from google import genai
from google.genai import types
from typing import Literal, Any, Dict, Callable, Optional, List, Union, Tuple

from google.genai.types import PartDict, ContentUnionDict, Content, Part, FileData, FunctionDeclaration, Schema, Type, \
    FunctionResponse

from repository.messages.models.message import Message, RoleMessage
from services.gemini_file import GeminiFileService
from utils.agents import BaseAgent
from vertexai.preview import tokenization

max_message_history_tokens=4000

class GeminiAgent(BaseAgent):

    def __init__(
            self,
            conversation_context: ConversationContext,
            system_prompt: str = "You are a helpful assistant.",
            model: str = config.gemini_model,
            clear_history: bool = True,
            min_tokens: Optional[int] = None,
            discussion_history: Optional[Union[types.ContentListUnion, types.ContentListUnionDict]] = None,
            additional_config: Optional[Dict[str, Any]] = None
    ):
        super().__init__(system_prompt=system_prompt, conversation_context=conversation_context, min_tokens=min_tokens)
        self.client = genai.Client(api_key=config.gemini_api_key)
        self.model = model
        self.system_prompt=system_prompt
        self.additional_config = additional_config or {}
        self.gemini_file_service = GeminiFileService(client=self.client)


        if discussion_history:
            self.discussion_history = discussion_history
        if clear_history:
            self.clear_discussion_history()

    def clear_discussion_history(self):
        """Reset the discussion history to initial state with system prompt."""
        self.discussion_history = []

    def get_tools_specifications(self):
        """Returns the tool specifications for Gemini."""
        #remove tool.function before passing it to functiondeclarations

        function_declarations = [
            FunctionDeclaration(
                name=tool["name"],
                description=tool['description'],
                parameters=Schema(
                    type=Type(tool['parameters']['type']),
                    properties=tool['parameters']['properties'],
                    required=tool['parameters'].get('required', [])
                ),

            ) for tool in self.tools.values() ]
        return [{"function_declarations": function_declarations}]



    def run(self, user_input: Message|None=None, max_iterations: int = 15) -> Tuple[str, int]:
        if user_input:
            self.add_message_to_message_history(user_input)

        content_config = types.GenerateContentConfig(
            system_instruction=self.system_prompt,
            tools= self.get_tools_specifications(),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(
                disable=True
            ),
            **self.additional_config
        )

        contents = self.get_last_messages_within_token_limit(max_message_history_tokens)
        response = self.client.models.generate_content(
            model=self.model,
            contents=contents,
            config=content_config,
        )
        total_token_count = response.usage_metadata.total_token_count

        while response.function_calls:
            fc_content = response.candidates[0].content
            contents.append(fc_content)

            fcs = response.function_calls
            function_responses_parts=[]
            for fc in fcs:
                result = self.tools[fc.name]['function'](self.conversation_context, **fc.args)
                function_response = FunctionResponse(name=fc.name,response=result)
                function_responses_parts.append(Part(function_response=function_response))
                print(f"Executed tool: {fc.name} with args: {fc.args}, result: {result}")

            contents.append(Content(parts=function_responses_parts))
            # send follow-up so Gemini can use result
            response = self.client.models.generate_content(
                model=self.model,
                contents=contents,
                config=content_config,
            )
            total_token_count += response.usage_metadata.total_token_count

        return response.text, total_token_count

    def get_last_messages_within_token_limit(self, token_limit: int) -> list:
        """
        Returns the last messages from the discussion history that do not surpass the token limit.
        Uses local token counting with vertexai.preview.tokenization.
        """
        try:
            tokenizer = tokenization.get_tokenizer_for_model(self.model)
        except ValueError:
            # Fallback to default tokenizer if specific model tokenizer is not available
            tokenizer = tokenization.get_tokenizer_for_model("gemini-1.5-pro-002")

        files_sent_in_messages = set()
        selected = []
        total_tokens = 0

        for message in reversed(self.discussion_history):
            m:Content = message
            if not isinstance(m, Content):
                continue
            result = tokenizer.count_tokens([part.text for part in m.parts if hasattr(part, "text")][0] or "")
            total_tokens += result.total_tokens
            if total_tokens > token_limit:
                break
            file_parts = [part for part in m.parts if hasattr(part, "file_data") and part.file_data]
            for part in file_parts:
                files_sent_in_messages.add(part.file_data.file_uri)
            selected = [m] + selected

        all_files = [ self.gemini_file_service.get_gemini_file(file_id)  for file_id in self.conversation_files]
        all_files_not_sent = [file for file in all_files if file and file.fileUri not in files_sent_in_messages]

        file_message = Content(
            role="user",
            parts=[Part(file_data=FileData(mime_type=file.mimeType, file_uri=file.fileUri)) for file in all_files_not_sent])
        if file_message.parts:
            selected = [file_message] + selected

        return selected

    def add_message_to_message_history(self, message: Message):
        parts : List[Part] = []
        if message.content:
            parts.append(Part(text=message.content))
        if message.files:
            for file_id in message.files:
                file = self.gemini_file_service.get_gemini_file(file_id)
                file_data = FileData(mime_type=file.mimeType,file_uri=file.fileUri)
                file_part= Part(file_data=file_data)
                parts.append(file_part)

        if message.audio:
            file = self.gemini_file_service.get_gemini_file(message.audio)
            if file:
                file_data = FileData(mime_type=file.mimeType, file_uri=file.fileUri)
                parts.append(Part(file_data=file_data))

        # map the values of role USER ASSISTANT to the expected string values "user" or "model"
        if message.role == RoleMessage.ASSISTANT:
            role = "model"
        else:
            role = "user"

        new_message: Content = Content(role=role, parts=parts)

        self.discussion_history.append(new_message)

    def load_conversation_history(self, messages: List[Message]):
        """Load conversation history into the agent."""
        self.clear_discussion_history()
        for message in messages:
            self.add_message_to_message_history(message)


    def simple_prompt_run(self, prompt: str) -> Tuple[str, int]:
        """
        Generate a response from Gemini using a simple prompt (no history, no tools).
        
        Args:
            prompt (str): A full user prompt including context and instruction.
            
        Returns:
            Tuple[str, int]: The generated output text and total token usage.
        """
        content = Content(parts=[Part(text=prompt)])

        content_config = types.GenerateContentConfig(
            system_instruction=self.system_prompt,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            **self.additional_config  # if you want temperature, etc.
        )

        response = self.client.models.generate_content(
            model=self.model,
            contents=[content],
            config=content_config,
        )

        output_text = response.text or ""
        total_token_count = response.usage_metadata.total_token_count

        return output_text, total_token_count
