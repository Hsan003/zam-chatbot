from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
import json
import time


class ResponseWrapperMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()

        # Call the next middleware/endpoint
        response = await call_next(request)

        # Only wrap JSON responses
        if response.headers.get("content-type", "").startswith("application/json"):
            # Get the original response body
            response_body = b""
            async for chunk in response.body_iterator:
                response_body += chunk

            try:
                # Parse the original JSON response
                original_data = json.loads(response_body.decode())

                # Determine if this is a success or error response
                is_success = 200 <= response.status_code < 300

                if is_success:
                    # Wrap success response
                    wrapped_response = {
                        "success": True,
                        "status_code": response.status_code,
                        "message": "Request completed successfully",
                        "data": original_data,
                        "timestamp": int(time.time()),
                        "processing_time": round(time.time() - start_time, 3)
                    }
                    if isinstance(original_data, list):
                        wrapped_response["count"] = len(original_data)
                    elif isinstance(original_data, dict) and "count" in original_data:
                        wrapped_response["count"] = original_data.get("count", 0)
                else:
                    # Wrap error response
                    wrapped_response = {
                        "success": False,
                        "status_code": response.status_code,
                        "message": self._extract_error_message(original_data),
                        "errors": self._extract_error_details(original_data),
                        "timestamp": int(time.time()),
                        "processing_time": round(time.time() - start_time, 3)
                    }

                # Create new headers without Content-Length
                new_headers = dict(response.headers)
                new_headers.pop("content-length", None)

                # Return the wrapped response
                return JSONResponse(
                    content=wrapped_response,
                    status_code=response.status_code,
                    headers=new_headers
                )

            except json.JSONDecodeError:
                # If response isn't valid JSON, return original response
                new_headers = dict(response.headers)
                new_headers.pop("content-length", None)

                return Response(
                    content=response_body,
                    status_code=response.status_code,
                    headers=new_headers
                )

        # Return original response for non-JSON responses
        return response

    def _extract_error_message(self, error_data):
        """Extract a main error message from various error formats"""
        if isinstance(error_data, dict):
            # FastAPI validation errors
            if "detail" in error_data:
                detail = error_data["detail"]
                if isinstance(detail, str):
                    return detail
                elif isinstance(detail, list) and len(detail) > 0:
                    # Take the first error message for the main message
                    first_error = detail[0]
                    if isinstance(first_error, dict):
                        return first_error.get("msg", "Validation error occurred")
                    return str(first_error)
                else:
                    return "Request validation failed"

            # Custom error responses
            elif "message" in error_data:
                return error_data["message"]
            elif "error" in error_data:
                return error_data["error"]

        elif isinstance(error_data, str):
            return error_data

        # Default message for unknown error formats
        return "An error occurred while processing the request"

    def _extract_error_details(self, error_data):
        """Extract detailed error information for frontend consumption"""
        if isinstance(error_data, dict):
            # FastAPI validation errors
            if "detail" in error_data:
                detail = error_data["detail"]
                if isinstance(detail, list):
                    # Format validation errors for frontend
                    formatted_errors = []
                    for error in detail:
                        if isinstance(error, dict):
                            formatted_error = {
                                "field": ".".join(str(loc) for loc in error.get("loc", [])),
                                "message": error.get("msg", "Invalid value"),
                                "type": error.get("type", "validation_error"),
                                "input": error.get("input")
                            }
                            # Remove None values
                            formatted_error = {k: v for k, v in formatted_error.items() if v is not None}
                            formatted_errors.append(formatted_error)
                        else:
                            formatted_errors.append({"message": str(error)})
                    return formatted_errors
                elif isinstance(detail, str):
                    return [{"message": detail}]
                else:
                    return [{"message": str(detail)}]

            # For custom error responses, return the original structure
            # but exclude common fields that are already in the main response
            filtered_data = {k: v for k, v in error_data.items()
                             if k not in ["message", "error", "detail"]}

            if filtered_data:
                return [filtered_data]
            else:
                return []

        elif isinstance(error_data, str):
            return [{"message": error_data}]
        elif isinstance(error_data, list):
            # If the original data is already a list, format each item
            formatted_errors = []
            for item in error_data:
                if isinstance(item, dict):
                    formatted_errors.append(item)
                else:
                    formatted_errors.append({"message": str(item)})
            return formatted_errors
        else:
            return [{"message": str(error_data)}]