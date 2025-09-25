import io
import unicodedata
import uuid
from typing import List, Optional,Dict,Set
import pinecone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException
from sqlalchemy import text
from starlette.responses import StreamingResponse

from repository import get_index
from core.config_yaml import load_bot_settings
from core.config import get_config
from repository.files_vault.files_collection_repository import FileCollectionRepository
from repository.files_vault.files_vault_repository import FilesVaultRepository
from repository.files_vault.models.file import FileCollection
from repository.users.models.user import User
from datetime import datetime
from core.prompts import SystemPrompts
from .types import *
from ..storage.azure_storage import AzureBlobService
from ..storage.local_storage import LocalStorageService

config = get_config()
rag_config = load_bot_settings().rag.retriever_args
file_collection_repository = FileCollectionRepository()

if config.storage_type.lower() == "azure":
    storage_service = AzureBlobService()
else:
    storage_service = LocalStorageService()

class FilesVaultService:

    @staticmethod
    def get_file(file_id: str, user: User) -> FileInfo:
        """
        Get file information by ID with proper validation
        """
        try:
            # Validate file ID format
            try:
                file_object_id = ObjectId(file_id)
            except InvalidId:
                raise HTTPException(status_code=400, detail="Invalid file ID format")

            # Fetch file from repository
            file = file_collection_repository.get_by_id(file_id)
            if not file:
                raise HTTPException(status_code=404, detail="File not found")

            # Check user ownership
            if file.user_id != str(user.id):
                raise HTTPException(status_code=403, detail="Unauthorized access to this file")

            return file.to_dict()

        except HTTPException:
            raise  # Re-raise existing HTTP exceptions
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Unexpected error fetching file: {str(e)}")

    @staticmethod
    def get_all_files(user_id: str) :
        """
        Get all files for a user with proper validation
        """
        try:
            files = file_collection_repository.get_by_user_id(user_id)
            print (files)
            print ("------------------------------")
            return [file.to_dict() for file in files]
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Unexpected error fetching files: {str(e)}")

    @staticmethod
    def sanitize_string(input_str: str) -> str:
        """
        Normalize the string to NFKD form and remove non-ASCII characters.
        Also replaces spaces with underscores.
        """
        normalized = unicodedata.normalize('NFKD', input_str)
        ascii_str = normalized.encode('ascii', 'ignore').decode('ascii')
        return ascii_str.replace(" ", "_")

    @staticmethod
    async def upload_file(file, user: User)-> FileUploadResponse:
        """
        Upload a file to Azure Blob Storage and create embeddings for its text chunks.

        Args:
            file: The file to upload
            user: User uploading the file

        Returns:
            dict: Contains the number of chunks created
        """

        # Generate a unique blob path
        unique_blob_path = f"zam/files/{user.id}/{FilesVaultService.sanitize_string(file.filename)}"

        file_bytes = await file.read()

        try:
            blob_path = storage_service.upload_file(file_bytes, unique_blob_path)
            print(f"Blob path: {blob_path}")
            print(f"blob unique path: {unique_blob_path}")
        except RuntimeError as e:
            raise HTTPException(status_code=500, detail=f"Azure Blob upload failed: {e}")

        # Extract text based on content type
        text = ""
        if file.content_type == "application/pdf":
            text = FilesVaultRepository.extract_text_from_pdf(file_bytes)
        elif file.content_type in (
            "application/msword",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        ):
            text = FilesVaultRepository.extract_text_from_doc(file_bytes)
        else:
            id_new_obj = file_collection_repository.create(
                FileCollection(
                    name=file.filename,
                    userid=str(user.id),
                    id=ObjectId(),
                    file_path=unique_blob_path,
                    last_modified=datetime.now().isoformat()
                )
            )
            return {
                "name": file.filename,
                "message": "File uploaded successfully",
                "status": "success",
                "file_id": str(id_new_obj)
            }

        if not text.strip():
            raise HTTPException(status_code=400, detail="No extractable text found in the file.")

        # Save extracted text as a .txt file in Azure
        try:
            filename_without_ext = unique_blob_path.rsplit("/", 1)[-1].rsplit(".", 1)[0]
            txt_blob_path = f"zam/files/{user.id}/extracted/{filename_without_ext}.txt"
            storage_service.upload_file(text.encode("utf-8"), txt_blob_path)
        except Exception as e:
            print(f"Failed to save .txt version: {e}")


        return await FilesVaultService.chunk_and_embed(
            file=file,
            text=text,
            unique_blob_path=unique_blob_path,
            blob_path=blob_path,
            user=user
        )

    @staticmethod
    async def chunk_and_embed(
        file,
        text: str,
        unique_blob_path: str,
        blob_path: str,
        user: User,
        max_length: Optional[int] = None,
        overlap: Optional[int] = None,
        index_name: Optional[str] = None,
        dimension: Optional[int] = None
    ) -> FileUploadResponse:

        if type(file) is str:
            filename = file
        else:
            filename = file.filename

        # Chunk and embed
        if not max_length and not overlap:
            chunks = FilesVaultRepository.chunk_text(text=text)
        else:
            chunks =  FilesVaultRepository.chunk_text(text=text, max_length=max_length, overlap=overlap)

        if not chunks:
            raise HTTPException(status_code=400, detail="Failed to create text chunks.")

        vectors = FilesVaultService.vectorize_chunks(
            chunks=chunks,
            file=file,
            user=user,
            blob_path=blob_path,
            index_name=index_name,
            dimension=dimension
        )
        print(f"Number of vectors created: {len(vectors)}")

        # Save file metadata to DB
        id_new_obj = file_collection_repository.create(
            FileCollection(
                name=filename,
                userid=str(user.id),
                id=ObjectId(),
                file_path=unique_blob_path,
                last_modified=datetime.now().isoformat()
            )
        )

        return {
            "name": filename,
            "message": "File uploaded successfully",
            "status": "success",
            "file_id": str(id_new_obj),
            "num_chunks": len(vectors),
        }

    @staticmethod
    async def download_file(
            file_id: str,
            user: User,
            custom_name: str | None = None
    ) -> StreamingResponse:
        """
        Download a file from the Azure Blob Storage container.

        Returns:
            The file content as bytes.
        """
        try:
            file = file_collection_repository.get_by_id(file_id)

            # If not found in user's files, check if it's a template
            if not file:
                raise HTTPException(status_code=404, detail="File not found")

            # Use the stored file path or construct it
            path = file.file_path if hasattr(file, 'file_path') and file.file_path else f"files_vault/{user.id}/{FilesVaultService.sanitize_string(file.name)}"

            file_data = storage_service.download_file(path)
            return StreamingResponse(
                io.BytesIO(file_data),
                media_type="application/octet-stream",
                headers={"Content-Disposition": f"attachment; filename={custom_name or file.name}"}
            )

        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to download file: {e}")

    @staticmethod
    def get_extracted_files_by_user(user_id : str) -> list[Dict[str, str]]:
        """
        Get a list of all extracted text files from the Azure Blob Storage.
        """
        files = storage_service.get_extracted_files(user_id)
        return files

    @staticmethod
    def get_extracted_texts_by_user(user_id: str) -> str:
        """
        Get a string of all extracted text files from the Azure Blob Storage.
        """
        files_content = storage_service.get_extracted_files(user_id)
        # make all files_content["content"] a single string
        extracted_files = ""
        for file in files_content:
            if "content" in file and file["content"]:
                extracted_files += "\n" + file["content"]
        return extracted_files
        
    @staticmethod
    def retrieve_text(query_text: str, user : User, top_k: int = rag_config.top_k, score_threshold: float = 0.5,filter_user_id: Optional[str] = None, index_name: Optional[str] = None , dimension: Optional[int] = None):
        """
        Retrieve and reorder text chunks relevant to the query across multiple files.

        Steps:
            1. Compute the query embedding.
            2. Query Pinecone for the top_k similar chunks.
            3. Filter out chunks with a similarity score below score_threshold.
            4. Group the chunks by file (using metadata such as 'file_name').
            5. For each file, reorder chunks by their original order (using 'chunk_index').
            6. Concatenate the text pieces per file.

        Returns:
            str: The concatenated text from the most relevant chunks.
        """

        query_vector = FilesVaultRepository.get_embedding(query_text)
        if not index_name:
            index = FilesVaultRepository.get_index()
        else:
            index = get_index(index_name=index_name, dimension=dimension)

        try:
            filter_conditions = []

            if filter_user_id:
                filter_conditions.append({"user_id": {"$eq": filter_user_id}})


            
            filter_condition = {"$and": filter_conditions} if filter_conditions else None

            print("Final filter condition:", filter_condition)
            result = index.query(vector=query_vector, top_k=top_k, include_metadata=True, filter=filter_condition)

        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Pinecone query error: {e}")

        '''matches = result.get("matches", [])
        if not matches:
            return {"text": ""}
        # Filter matches based on a similarity threshold
        filtered_matches = [m for m in matches if m.get("score", 0) >= score_threshold]
        if not filtered_matches:
            return {"text": ""}

        # Group matches by file using metadata field "file_name"
        file_groups = {}
        for m in filtered_matches:
            metadata = m.get("metadata", {})
            file_name = metadata.get("file_name", "unknown")
            file_groups.setdefault(file_name, []).append(m)

        # For each file group, sort chunks by their original order (using "chunk_index")
        file_texts = {}
        for file_name, group in file_groups.items():
            try:
                sorted_group = sorted(group, key=lambda m: int(m["metadata"].get("chunk_index", 0)))
            except Exception:
                # Fallback if chunk_index is missing or not convertible to int
                sorted_group = group
            concatenated = "\n\n".join(m["metadata"].get("text", "") for m in sorted_group)
            file_texts[file_name] = concatenated

        final_text = "\n\n".join(file_texts[f] for f in sorted(file_texts.keys()))

        return {"text": final_text}'''
        matches = result.get("matches", [])
        if not matches:
            print("No matches found")
            return {"text": "", "file_names": []}

        # Filter matches based on a similarity threshold
        filtered_matches = [m for m in matches if m.get("score", 0) >= score_threshold]
        if not filtered_matches:
            print("No matches above score threshold")
            return {"text": "", "file_names": []}

        # Group matches by file using metadata field "file_name"
        file_groups = {}
        for m in filtered_matches:
            metadata = m.get("metadata", {})
            file_name = metadata.get("file_name", "unknown")
            file_groups.setdefault(file_name, []).append(m)

        # For each file group, sort chunks by their original order (using "chunk_index")
        file_texts = {}
        for file_name, group in file_groups.items():
            try:
                sorted_group = sorted(group, key=lambda m: int(m["metadata"].get("chunk_index", 0)))
            except Exception:
                # Fallback if chunk_index is missing or not convertible to int
                sorted_group = group
            concatenated = "\n\n".join(m["metadata"].get("text", "") for m in sorted_group)
            file_texts[file_name] = concatenated

        final_text = "\n\n".join(file_texts[f] for f in sorted(file_texts.keys()))
        file_names = list(file_texts.keys())
        top_chunks = [
            {
                "text": m["metadata"].get("text", ""),
                "score": m.get("score", 0),
                "file_name": m["metadata"].get("file_name", "unknown"),
                "chunk_index": m["metadata"].get("chunk_index", 0)
            }
            for m in filtered_matches
        ]

        return {
            "text": final_text,
            "file_names": file_names,
            "chunks": top_chunks 
        }

    @staticmethod
    def vectorize_chunks(chunks:list[str] ,file ,user: User, blob_path: str ,index_name: Optional[str], dimension: int)-> str:
        print("dimension", dimension)
        vectors = []
        if type(file) is str:
            filename = file
        else:
            filename = file.filename
        if index_name :
            index = get_index(index_name=index_name,dimension=dimension)
        else :
            index = FilesVaultRepository.get_index()
        for i, chunk in enumerate(chunks):
            print(f"Processing chunk {i + 1} of {len(chunks)}")
            FilesVaultRepository.set_embedding(dimension=dimension)
            embedding = FilesVaultRepository.get_embedding(chunk)
            safe_filename = FilesVaultService.sanitize_string(filename)
            record_id = f"{safe_filename}_{i}_{uuid.uuid4()}"
            metadata = {
                "file_name": filename,
                "chunk_index": i,
                "text": chunk,
                "blob_path": blob_path,
                "user_id": user.id,
            }
            vectors.append((record_id, embedding, metadata))

        try:
            for i in range(0, len(vectors), 20):
                index.upsert(vectors=vectors[i:i + 20])
                print(f"Upserted {len(vectors[i:i + 20])} vectors to Pinecone")
            print(f"Success: Total vectors upserted: {len(vectors)}")
            return vectors


        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Pinecone upsert error: {e}")

    @staticmethod
    def delete_index(index_name: str):
        if index_name in pinecone.list_indexes():
            pinecone.delete_index(index_name)
            print(f"🗑️ Deleted index: {index_name}")
        else:
            print(f"⚠️ Index '{index_name}' not found. Skipping deletion.")


    @staticmethod
    def list_files(user: User)-> List[FileInfo]:
        """
        List all files stored in the Azure Blob Storage container.

        You can optionally filter by a prefix (e.g., folder path).
        """
        try:
            files = file_collection_repository.get_by_user_id(user.id)
            files_dict = [file.to_dict() for file in files]
            return files_dict
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to list files: {e}")

    # @staticmethod
    # async def process_file(file, task_prompt: str, user: User, conversation_id: str = None, type_to_process: str = "contract")-> ProcessFileResponse:
    #     """Process a file and return the processed data."""
    #     from utils.file_sections_managment import FileAnalysisManager

    #     try:
    #         # Validate and get system prompt
    #         if not type_to_process in SystemPrompts.FILE_ANALYSIS_PROMPTS:
    #             type_to_process = "contract"

    #         system_prompt = SystemPrompts.FILE_ANALYSIS_PROMPTS[type_to_process]
    #         if not system_prompt:
    #             raise HTTPException(
    #                 status_code=400,
    #                 detail="Invalid document type for analysis"
    #             )

    #         # Process the file
    #         response = await FileAnalysisManager.process_file(
    #             system_prompt=system_prompt,
    #             task_prompt=task_prompt,
    #             file=file,
    #             user=user,
    #             conversation_id=conversation_id
    #         )
    #         return response

    #     except Exception:
    #         print(f"File processing error.")
    #         raise HTTPException(
    #             status_code=500,
    #             detail="Failed to process file. Please try again later."
    #         )

    @staticmethod
    def delete_file(file_id, user: User)-> FileDeleteResponse:
        """Delete a file and any associated embeddings from Pinecone."""
        try:
            # First get the file from collection to ensure it exists and get correct path
            file = file_collection_repository.get_by_id(file_id)
            if not file:
                raise HTTPException(status_code=404, detail="File not found in collection")
                # Check user ownership
            if user and file.user_id != str(user.id):
                raise HTTPException(status_code=403, detail="Unauthorized access to this file")

            # Use the stored file path if available, otherwise construct it
            path = file.file_path if file.file_path else f"files_vault/{user.id}/{file.name}"

            # Delete from Storage
            try:
                storage_service.delete_file(path)
            except Exception as e:
                print(f"Azure deletion error: {str(e)}")
                # Continue with other deletions even if Azure fails

            # Delete from collection
            file_collection_repository.delete(file_id)

            # Delete from Pinecone
            try:
                index = FilesVaultRepository.get_index()
                dummy_vector = [0.0] * config.embedding_dim

                # Try both the constructed path and stored path
                filter_condition = {
                    "$or": [
                        {"blob_path": {"$eq": path}},
                        {"file_name": {"$eq": file.name}}
                    ]
                }

                query_response = index.query(
                    vector=dummy_vector,
                    filter=filter_condition,
                    top_k=10000,
                    include_metadata=False
                )

                ids_to_delete = [match["id"] for match in query_response.get("matches", [])]
                if ids_to_delete:
                    index.delete(ids=ids_to_delete)

            except Exception as e:
                print(f"Pinecone deletion error: {str(e)}")
                # Continue even if Pinecone deletion fails

            return {"status": "deleted", "file_path": path}

        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to delete file: {str(e)}")


    @staticmethod
    def create_pdf_from_chunks(chunks: List[str], filename: str, user: User):
        """
        Create a PDF from text chunks and save it to Azure Blob Storage.

        Args:
            chunks: List of text chunks to combine
            filename: Name for the output PDF file
            user: User creating the PDF

        Returns:
            dict: Contains the blob path and status
        """
        # Combine chunks in order
        combined_text = "\n\n".join(chunks)

        # Generate PDF
        pdf_bytes = FilesVaultRepository.create_pdf_from_text(
            combined_text,
            title=filename
        )

        # Generate unique blob path
        safe_filename = FilesVaultService.sanitize_string(filename)
        if not safe_filename.lower().endswith('.pdf'):
            safe_filename += '.pdf'

        unique_blob_path = f"files_vault/{user.id}/{safe_filename}"

        try:
            # Upload to Azure Blob Storage
            blob_path = storage_service.upload_file(pdf_bytes, unique_blob_path)

            # Create file collection entry
            id_new_obj = file_collection_repository.create(
                FileCollection(
                    name=filename,
                    categories=[],  # Can be customized as needed
                    user_id=user.id,
                    _id=ObjectId(),
                )
            )

            return {
                "status": "success",
                "blob_path": blob_path,
                "filename": filename,
                "file_id": str(id_new_obj)
            }

        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to create and upload PDF: {str(e)}"
            )

    @staticmethod
    def create_doc_from_chunks(chunks: List[str], filename: str, user: User):
        """
        Create a Word document from text chunks and save it to Azure Blob Storage.

        Args:
            chunks: List of text chunks to combine
            filename: Name for the output DOCX file
            user: User creating the document

        Returns:
            dict: Contains the blob path and status
        """
        # Combine chunks in order
        combined_text = "\n\n".join(chunks)

        # Generate DOCX
        doc_bytes = FilesVaultRepository.create_doc_from_text(
            combined_text,
            title=filename
        )

        # Generate unique blob path and ensure filename has extension
        safe_filename = FilesVaultService.sanitize_string(filename)
        if not safe_filename.lower().endswith('.docx'):
            safe_filename += '.docx'

        unique_blob_path = f"files_vault/{user.id}/{safe_filename}"

        try:
            # Upload to Azure Blob Storage
            blob_path = storage_service.upload_file(doc_bytes, unique_blob_path)

            # Create file collection entry with extension in the name
            id_new_obj = file_collection_repository.create(
                FileCollection(
                    name=safe_filename,  # Use safe_filename which includes extension
                    categories=[],
                    user_id=user.id,
                    _id=ObjectId(),
                    file_path=unique_blob_path  # Also store the full path
                )
            )

            return {
                "status": "success",
                "blob_path": blob_path,
                "filename": filename,
                "file_id": str(id_new_obj)
            }

        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to create and upload DOCX: {str(e)}"
            )

    @staticmethod
    def get_file_with_metadata(user_id: str, filename: str) -> Optional[Dict]:
        """
        Get file with complete metadata including:
        - Name
        - Last modified date
        - File size (weight)
        - Categories
        """
        document = file_collection_repository.get_by_user_id_and_name(user_id=user_id,name=filename)


        if not document:
            return None
        document= document.to_dict()
        # Get size from blob storage
        size_kb = storage_service.get_blob_size(document["file_path"])

        return {
            "filename": document["name"],
            "last_modified": document["last_modified"].isoformat(),
            "size_kb": size_kb,
            "categories": document.get("categories", []),
        }
    
    @staticmethod
    def get_files_metadata(user_id: str, filenames: List[str]) -> List[Dict]:
        """
        Batch get metadata for multiple files
        Args:
            user_id: Owner user ID
            filenames: List of filenames to retrieve
        Returns:
            List of file metadata dictionaries
        """
        return [
            FilesVaultService.get_file_with_metadata(user_id, filename)
            for filename in filenames
        ]

    # Get user files with coherent overlap    

    # @staticmethod
    # def get_user_files_content_from_pinecone(user_id: str , max_results: int = 100):
    #     import re
    #     import numpy as np

    #     dim = config.embedding_dim  
    #     dummy_vector = np.zeros(dim).tolist()

    #     results = FilesVaultRepository.get_index().query(
    #         vector=dummy_vector,
    #         top_k=max_results,
    #         include_metadata=True,
    #         filter={"user_id": {"$eq": user_id}}
    #     )

    #     items = []
    #     for match in results.get("matches", []):
    #         metadata = match.get("metadata", {})
    #         items.append({
    #             "text": metadata.get("text", ""),
    #             "file_name": metadata.get("file_name", ""),
    #             "chunk_index": metadata.get("chunk_index", 0)
    #         })

    #     sorted_items = sorted(items, key=lambda x: (x["file_name"], x["chunk_index"]))
    #     text_results = [item["text"] for item in sorted_items]

    #     # Join into a single paragraph
    #     combined_text = "\n".join(text_results)

    #     # Split into sentences (basic split, you can improve with NLP if needed)
    #     sentences = re.split(r'(?<=[.!?])\s+', combined_text)

    #     # Remove exact duplicate sentences while preserving order
    #     seen = set()
    #     unique_sentences = []
    #     for sentence in sentences:
    #         cleaned = sentence.strip()
    #         if cleaned and cleaned not in seen:
    #             seen.add(cleaned)
    #             unique_sentences.append(cleaned)

    #     final_paragraph = " ".join(unique_sentences)
    #     return final_paragraph

    # Get user files with fixed overlap
    @staticmethod
    def get_user_files_content_from_pinecone(user_id: str, max_results: int = 100):
        import numpy as np

        dim = config.embedding_dim  
        dummy_vector = np.zeros(dim).tolist()

        results = FilesVaultRepository.get_index().query(
            vector=dummy_vector,
            top_k=max_results,
            include_metadata=True,
            filter={"user_id": {"$eq": user_id}}
        )

        items = []
        for match in results.get("matches", []):
            metadata = match.get("metadata", {})
            items.append({
                "text": metadata.get("text", ""),
                "file_name": metadata.get("file_name", ""),
                "chunk_index": metadata.get("chunk_index", 0)
            })

        # Sort chunks correctly
        sorted_items = sorted(items, key=lambda x: (x["file_name"], x["chunk_index"]))

        cleaned_texts = []
        last_text = ""

        overlap_size = 50  # <-- Adjust this based on your YAML config

        for item in sorted_items:
            current_text = item["text"].strip()

            # Try to detect and trim the overlap between last_text and current_text
            if last_text:
                # Compare overlapping tail of last_text with head of current_text
                overlap_tail = last_text[-overlap_size:]
                if current_text.startswith(overlap_tail):
                    current_text = current_text[len(overlap_tail):].lstrip()

            cleaned_texts.append(current_text)
            last_text += current_text  # Keep accumulating to detect next overlap

        final_paragraph = "\n\n".join(cleaned_texts)
        return final_paragraph



