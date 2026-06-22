import io

from docx import Document
from msg_parser import MsOxMessage
from pptx import Presentation
from PyPDF2 import PdfReader


class DataReader:

    def pdf_reader_from_azure(self, filename: str):
        obj = open(filename, "rb")
        pdfread = PdfReader(obj)
        return filename, pdfread.pages

    def pdf_reader_from_bytes(self, bytes_file):
        reader = PdfReader(io.BytesIO(bytes_file))
        return reader.pages

    def word_reader_from_bytes(self, bytes_file):
        document = Document(io.BytesIO(bytes_file))
        fullText = []
        for para in document.paragraphs:
            fullText.append(para.text)
        return "\n".join(fullText)

    def msg_reader_from_bytes(self, bytes_file):
        msg_obj = MsOxMessage(bytes_file)
        result = msg_obj.body
        return result

    def ppt_reader_from_bytes(self, bytes_file):
        def get_tables_from_presentation(pres):
            tables = list()
            for slide in pres.slides:
                for shp in iter(slide.shapes):
                    if shp.has_table:
                        table = shp.table
                        tables.append(table)
            return tables

        def iter_to_nonempty_table_cells(tbl):
            for ridx in range(sum(1 for _ in iter(tbl.rows))):
                for cidx in range(sum(1 for _ in iter(tbl.columns))):
                    cell = tbl.cell(ridx, cidx)
                    txt = type("")(cell.text)
                    txt = txt.strip()
                    if len(txt) > 1:
                        yield txt

        pres = Presentation(io.BytesIO(bytes_file))
        tables = get_tables_from_presentation(pres)
        result = str()
        for tbl in tables:
            it = iter_to_nonempty_table_cells(tbl)
            result += " ".join(it)

        for slide in pres.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    result += "".join(shape.text)

        return result
