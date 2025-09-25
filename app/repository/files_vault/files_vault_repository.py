import re
import tempfile
from io import BytesIO
import re
from typing import Optional

from langchain_community.document_loaders.pdf import PyPDFLoader
from langchain_openai import  AzureOpenAIEmbeddings

from core.config import get_config
from core.config_yaml import load_bot_settings
from repository import get_index

# from reportlab.pdfgen import canvas
# from reportlab.lib.pagesizes import letter
# from reportlab.platypus import SimpleDocTemplate, Paragraph
# from reportlab.lib.styles import getSampleStyleSheet
# from reportlab.lib.units import inch
# from reportlab.lib import colors
# from reportlab.lib.styles import ParagraphStyle
# from reportlab.platypus import Spacer
# from docx import Document
# from docx.shared import Pt, RGBColor, Inches
# from docx.enum.text import WD_ALIGN_PARAGRAPH
# from core.config import get_config
# from openai import OpenAI

bot_config = load_bot_settings()
config = get_config()
default_index_name = config.pinecone_index_name

default_chunk_size = bot_config.rag.retriever_args.chunk_size
default_overlap = bot_config.rag.retriever_args.overlap

class FilesVaultRepository:
    embeddings = AzureOpenAIEmbeddings(
        model=config.embedding_model,
    )

    @staticmethod
    def get_embedding(text: str):
        """Compute the embedding vector for the given text."""


        return FilesVaultRepository.embeddings.embed_query(text)

    @staticmethod
    def set_embedding(model : Optional[str] = "text-embedding-3-large" , dimension: Optional[int] = 3072):
        """Reinitialize the embeddings object with the given dimension."""
        FilesVaultRepository.embeddings = AzureOpenAIEmbeddings(
            model=model,
            dimensions=dimension
        )

    @staticmethod
    def chunk_text(text: str, max_length: int = 500, overlap: int = 100) -> list[str]:
        # Découpe par phrases (en gardant la ponctuation)
        sentences = re.split(r'(?<=[.!?]) +', text.strip())
        chunks = []
        current_chunk = []
        current_length = 0
        print("max_length", max_length)
        print("overlap", overlap)
        for sentence in sentences:
            if not sentence.strip():
                continue
            sentence_length = len(sentence)
            if current_length + sentence_length <= max_length:
                current_chunk.append(sentence)
                current_length += sentence_length
            else:
                # Finaliser le chunk
                chunks.append(" ".join(current_chunk).strip())

                # Gérer l'overlap logique (on garde des phrases entières)
                overlap_chunk = []
                overlap_len = 0
                for s in reversed(current_chunk):
                    if overlap_len + len(s) <= overlap:
                        overlap_chunk.insert(0, s)
                        overlap_len += len(s)
                    else:
                        break

                current_chunk = overlap_chunk + [sentence]
                current_length = sum(len(s) for s in current_chunk)

        if current_chunk:
            chunks.append(" ".join(current_chunk).strip())

        return chunks


    @staticmethod
    def extract_text_from_pdf(file_bytes: bytes) -> str:
        """Extract text from a PDF using LangChain's PyPDFLoader."""
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as temp_pdf:
            temp_pdf.write(file_bytes)
            temp_pdf.flush()
            temp_name = temp_pdf.name

        try:
            # File is closed but not deleted, so PyPDFLoader can access it
            loader = PyPDFLoader(temp_name)
            documents = loader.load()
            raw_text = "\n".join(doc.page_content for doc in documents)
            return FilesVaultRepository.clean_text(raw_text)
        finally:
            # Clean up the temporary file manually
            import os
            try:
                os.unlink(temp_name)
            except OSError:
                pass

    @staticmethod
    def extract_text_from_doc(file_bytes: bytes) -> str:
        """Extract text from a DOCX file using python-docx."""
        from docx import Document
        document = Document(BytesIO(file_bytes))
        text = "\n".join(para.text for para in document.paragraphs)
        return text


    @staticmethod
    def clean_text(text: str) -> str:
        text = re.sub(r'(?<!\n)\n(?!\n)', ' ', text)  # soft line breaks → space
        text = re.sub(r'\n{2,}', '\n\n', text)        # normalize multiple newlines
        text = re.sub(r'[ \t]+', ' ', text)           # remove weird spacing
        return text.strip()


    @staticmethod
    def get_index():
        print(f"Getting index: {default_index_name}")
        return get_index(default_index_name)

    # @staticmethod
    # def create_pdf_from_text(text: str, title: str = "Document") -> bytes:
    #     """Create a well-formatted PDF document from text with dynamic title handling.
        
    #     Args:
    #         text: The text content to convert to PDF
    #         title: The title for the document (extracted from content if not provided)
                
    #     Returns:
    #         bytes: The generated PDF file as bytes
    #     """
    #     # Look for "TITLE:" in the text first
    #     lines = text.split('\n')
    #     for i, line in enumerate(lines):
    #         if line.strip().startswith("TITLE:"):
    #             title = line.replace("TITLE:", "").strip().replace('#', '').replace('*', '')
    #             # Remove the title line from the text
    #             lines.pop(i)
    #             text = '\n'.join(lines)
    #             break
    #         # If no "TITLE:" found, try other patterns
    #         elif i == 0 and (
    #             any(lines[0].strip().startswith(word) for word in ['AGREEMENT', 'CONTRACT']) or
    #             lines[0].isupper() or
    #             ':' in lines[0]
    #         ):
    #             title = lines[0].strip().replace('#', '').replace('*', '').strip()
    #             # Remove the title from the text to avoid duplication
    #             text = '\n'.join(lines[1:])
        
    #     buffer = BytesIO()
    #     doc = SimpleDocTemplate(
    #         buffer,
    #         pagesize=letter,
    #         rightMargin=72,
    #         leftMargin=72,
    #         topMargin=72,
    #         bottomMargin=72
    #     )
        
    #     styles = getSampleStyleSheet()
        
    #     # Custom styles
    #     styles.add(ParagraphStyle(name='SectionTitle', 
    #                             fontSize=13,
    #                             fontName='Helvetica-Bold',
    #                             spaceAfter=8,
    #                             spaceBefore=18,
    #                             textColor=colors.HexColor("#333333")))
        
    #     styles.add(ParagraphStyle(name='SubSection',
    #                             fontSize=11,
    #                             fontName='Helvetica-Bold',
    #                             spaceAfter=6,
    #                             spaceBefore=12))
        
    #     styles.add(ParagraphStyle(name='SignatureLeft',
    #                             fontSize=10,
    #                             fontName='Helvetica',
    #                             leftIndent=0,
    #                             spaceBefore=30))
        
    #     styles.add(ParagraphStyle(name='SignatureRight',
    #                             fontSize=10,
    #                             fontName='Helvetica',
    #                             leftIndent=300,
    #                             spaceBefore=30))
        
    #     # Normal style modifications
    #     normal_style = styles['Normal']
    #     normal_style.fontSize = 10
    #     normal_style.leading = 13
    #     normal_style.spaceAfter = 8
        
    #     # Title style modifications
    #     title_style = styles['Title']
    #     title_style.fontSize = 16
    #     title_style.spaceAfter = 18
    #     title_style.spaceBefore = 0
    #     title_style.textColor = colors.HexColor("#11557c")
        
    #     flowables = []
        
    #     # Extract title from text if it follows common patterns
    #     title_lines = [line.strip() for line in text.split('\n') if line.strip()]
    #     if not title or title == "Document":
    #         if len(title_lines) > 1 and not title_lines[0].startswith(('=====', '#')):
    #             possible_title = title_lines[0]
    #             if len(possible_title) < 80 and not possible_title.endswith('.pdf'):
    #                 title = possible_title
        
    #     # Add title
    #     flowables.append(Paragraph(title, title_style))
    #     flowables.append(Spacer(1, 12))  # Add some space after title
        
    #     # Process the text content
    #     sections = [s.strip() for s in text.split('--') if s.strip()]
    #     for section in sections:
    #         if not section or section.startswith('====='):
    #             continue
                
    #         # Split section into potential title and content
    #         lines = [line.strip() for line in section.split('\n') if line.strip()]
    #         if not lines:
    #             continue
                
    #         # First line is likely the section title if it's short and ends with colon
    #         first_line = lines[0]
    #         if (len(first_line) < 50 and 
    #             (first_line.endswith(':') or first_line.isupper()) and 
    #             not any(c.isdigit() for c in first_line)):
    #             section_title = first_line
    #             section_content = '\n'.join(lines[1:])
    #         else:
    #             section_title = None
    #             section_content = section
                
    #         # Add section title if we found one
    #         if section_title:
    #             flowables.append(Paragraph(section_title, styles['SectionTitle']))
                
    #         # Process section content
    #         if section_content:
    #             paragraphs = [p.strip() for p in section_content.split('\n\n') if p.strip()]
    #             for para in paragraphs:
    #                 # Remove the markdown skip check
    #                 if para.startswith('====='):  # Keep only the separator check
    #                     continue
                        
    #                 # Handle headers (lines starting with #)
    #                 if para.startswith('#'):
    #                     header_level = len(para.split()[0])  # Count the number of #
    #                     header_text = para.lstrip('#').strip()
    #                     if header_level <= 2:
    #                         flowables.append(Paragraph(header_text, styles['SectionTitle']))
    #                     else:
    #                         flowables.append(Paragraph(header_text, styles['SubSection']))
    #                 # Handle numbered lists and other content
    #                 elif (len(para) < 60 and 
    #                     (para[0].isdigit() and para[1] in ('.', ')')) or 
    #                     (para.startswith('-') and ':' in para)):
    #                     flowables.append(Paragraph(para, styles['SubSection']))
    #                 else:
    #                     flowables.append(Paragraph(para, normal_style))
        
    #     # Build the PDF
    #     doc.build(flowables)
        
    #     # Get the value from the BytesIO buffer
    #     pdf_bytes = buffer.getvalue()
    #     buffer.close()
        
    #     return pdf_bytes

    # @staticmethod
    # def create_doc_from_text(text: str, title: str = "Document") -> bytes:
    #     """Create a well-formatted DOCX document from text with dynamic title handling.
        
        
    #     Args:
    #         text: The text content to convert to DOCX
    #         title: The title for the document (extracted from content if not provided)
                
    #     Returns:
    #         bytes: The generated DOCX file as bytes
    #     """
    #     doc = Document()
        
        
    #     # Title handling
    #     lines = text.split('\n')
    #     for i, line in enumerate(lines):
    #         if line.strip().startswith("TITLE:"):
    #             title = line.replace("TITLE:", "").strip().replace('#', '').replace('*', '')
    #             lines.pop(i)
    #             text = '\n'.join(lines)
    #             break
        
    #     # Add title
    #     title_paragraph = doc.add_paragraph()
    #     title_run = title_paragraph.add_run(title)
    #     title_run.font.size = Pt(16)
    #     title_run.font.bold = True
    #     title_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
    #     # Process content
    #     sections = [s.strip() for s in text.split('--') if s.strip()]
    #     for section in sections:
    #         if not section:
    #             continue
                
    #         lines = [line.strip() for line in section.split('\n') if line.strip()]
    #         for line in lines:
    #             if line.startswith('#'):
    #                 # Handle headers
    #                 level = len(line.split()[0])
    #                 text = line.lstrip('#').strip()
    #                 p = doc.add_paragraph()
    #                 run = p.add_run(text)
    #                 run.font.size = Pt(13 if level <= 2 else 11)
    #                 run.font.bold = True
    #             elif line.startswith('-') or (line[0].isdigit() and line[1] in ('.', ')')):
    #                 # Handle lists
    #                 p = doc.add_paragraph(line, style='List Bullet' if line.startswith('-') else 'List Number')
    #             else:
    #                 # Normal text
    #                 p = doc.add_paragraph(line)
    #                 p.paragraph_format.space_after = Pt(8)
        
    #     # Convert to bytes
    #     doc_buffer = BytesIO()
    #     doc.save(doc_buffer)
    #     doc_bytes = doc_buffer.getvalue()
    #     doc_buffer.close()
        
    #     return doc_bytes


    # @staticmethod
    # def analyze_document_categories(text: str, categories: list) -> str:
    #     """Analyze document content and suggest categories using DeepSeek."""
    #     config = get_config()
    #     client = OpenAI(
    #         api_key=config.deepseek_api_key,
    #         base_url="https://api.deepseek.com/v1"
    #     )

    #     system_prompt = """You are a legal document classifier specializing in identifying specific document types. 
    #     Pay special attention to common legal documents like NDAs, contracts, and agreements. Match the document with 
    #     the most specific category available. For example, if the document is an NDA, prefer 'Confidentiality Agreement & NDA' 
    #     over general categories like 'Legal guidance'."""
        
    #     categories_list = "\n".join([f"- {cat}" for cat in categories])
    #     user_prompt = f"""Analyze this legal document and select the most specific matching categories from this list:
    #     {categories_list}
        
    #     Document text:
    #     {text[:2000]}...
        
    #     Important:
    #     - Choose the most specific matching category (avoid generic categories if specific ones apply)
    #     - Return only exact category names from the list
    #     - Maximum 3 categories
    #     - Return each category on a new line
    #     """

    #     try:
    #         response = client.chat.completions.create(
    #             model="deepseek-chat",
    #             messages=[
    #                 {"role": "system", "content": system_prompt},
    #                 {"role": "user", "content": user_prompt}
    #             ],
    #             temperature=0.1,
    #             max_tokens=150
    #         )
    #         return response.choices[0].message.content.strip()
    #     except Exception as e:
    #         raise RuntimeError(f"Failed to analyze document: {str(e)}")
