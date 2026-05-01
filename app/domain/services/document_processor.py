from abc import ABC, abstractmethod
from typing import List, BinaryIO
from dataclasses import dataclass


@dataclass
class ExtractedContent:
    """Resultado da extração de conteúdo."""

    text: str
    metadata: dict
    tables: List[List[List[str]]] = None
    images_count: int = 0
    pages_count: int = 0

    def __post_init__(self):
        if self.tables is None:
            self.tables = []


class IDocumentProcessor(ABC):
    """Interface para processadores de documentos."""

    @abstractmethod
    def extract_text(self, file_content: bytes) -> ExtractedContent:
        """Extrai texto do documento."""
        pass

    @abstractmethod
    def supports(self, mime_type: str) -> bool:
        """Verifica se suporta o tipo MIME."""
        pass


class PDFProcessor(IDocumentProcessor):
    """Processador de arquivos PDF."""

    def extract_text(self, file_content: bytes) -> ExtractedContent:
        import fitz  # PyMuPDF

        doc = fitz.open(stream=file_content, filetype="pdf")
        text_parts = []
        tables = []

        for page in doc:
            text_parts.append(page.get_text())
            # Extração básica de tabelas
            tabs = page.find_tables()
            if tabs.tables:
                for tab in tabs.tables:
                    tables.append(tab.extract())

        full_text = "\n".join(text_parts)

        return ExtractedContent(
            text=full_text,
            metadata={
                "title": doc.metadata.get("title", ""),
                "author": doc.metadata.get("author", ""),
                "subject": doc.metadata.get("subject", ""),
            },
            tables=tables,
            images_count=sum(1 for page in doc for img in page.get_images()),
            pages_count=len(doc),
        )

    def supports(self, mime_type: str) -> bool:
        return mime_type in ["application/pdf", "application/x-pdf"]


class DOCXProcessor(IDocumentProcessor):
    """Processador de arquivos DOCX."""

    def extract_text(self, file_content: bytes) -> ExtractedContent:
        from docx import Document
        import io

        doc = Document(io.BytesIO(file_content))

        text_parts = []
        for para in doc.paragraphs:
            text_parts.append(para.text)

        # Extrair tabelas
        tables = []
        for table in doc.tables:
            table_data = []
            for row in table.rows:
                row_data = [cell.text for cell in row.cells]
                table_data.append(row_data)
            tables.append(table_data)

        return ExtractedContent(
            text="\n".join(text_parts),
            metadata={
                "title": doc.core_properties.title or "",
                "author": doc.core_properties.author or "",
                "created": str(doc.core_properties.created) if doc.core_properties.created else "",
            },
            tables=tables,
        )

    def supports(self, mime_type: str) -> bool:
        return mime_type in [
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ]


class ExcelProcessor(IDocumentProcessor):
    """Processador de arquivos Excel."""

    def extract_text(self, file_content: bytes) -> ExtractedContent:
        import pandas as pd
        import io

        # Tenta ler como Excel
        try:
            excel_file = pd.ExcelFile(io.BytesIO(file_content))
        except:
            # Tenta como CSV
            try:
                df = pd.read_csv(io.BytesIO(file_content))
                text = df.to_string()
                return ExtractedContent(
                    text=text,
                    metadata={"sheets": 1, "rows": len(df), "columns": len(df.columns)},
                    tables=[df.head(100).values.tolist()],
                )
            except:
                raise ValueError("Cannot parse file as Excel or CSV")

        all_sheets_text = []
        all_tables = []
        sheet_info = {}

        for sheet_name in excel_file.sheet_names:
            df = pd.read_excel(excel_file, sheet_name=sheet_name)
            all_sheets_text.append(f"=== Sheet: {sheet_name} ===")
            all_sheets_text.append(df.to_string())
            all_tables.append(df.head(100).values.tolist())
            sheet_info[sheet_name] = {"rows": len(df), "columns": len(df.columns)}

        return ExtractedContent(
            text="\n\n".join(all_sheets_text),
            metadata={"sheets": len(excel_file.sheet_names), "sheet_info": sheet_info},
            tables=all_tables,
        )

    def supports(self, mime_type: str) -> bool:
        return mime_type in [
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "application/vnd.ms-excel",
            "text/csv",
        ]


class DocumentProcessorService:
    """Serviço para processar diferentes tipos de documentos."""

    def __init__(self):
        self.processors: List[IDocumentProcessor] = [
            PDFProcessor(),
            DOCXProcessor(),
            ExcelProcessor(),
        ]

    def get_processor(self, mime_type: str) -> IDocumentProcessor:
        """Retorna o processador adequado para o tipo MIME."""
        for processor in self.processors:
            if processor.supports(mime_type):
                return processor
        raise ValueError(f"Unsupported mime type: {mime_type}")

    def process(self, file_content: bytes, mime_type: str) -> ExtractedContent:
        """Processa o arquivo e extrai conteúdo."""
        processor = self.get_processor(mime_type)
        return processor.extract_text(file_content)

    def chunk_text(self, text: str, chunk_size: int = 1000, overlap: int = 200) -> List[dict]:
        """Divide texto em chunks com overlap."""
        chunks = []
        start = 0
        chunk_index = 0

        while start < len(text):
            end = min(start + chunk_size, len(text))

            # Tenta quebrar em quebra de linha ou espaço
            if end < len(text):
                # Procura quebra de linha
                newline_pos = text.rfind("\n", start, end)
                if newline_pos > start + chunk_size // 2:
                    end = newline_pos
                else:
                    # Procura espaço
                    space_pos = text.rfind(" ", start, end)
                    if space_pos > start + chunk_size // 2:
                        end = space_pos

            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append({
                    "content": chunk_text,
                    "index": chunk_index,
                    "start_char": start,
                    "end_char": end,
                })
                chunk_index += 1

            start = end - overlap

        return chunks
