import os

import docx
import pypdf


class StatementReader:
    def read_text(self, file):
        raise NotImplementedError('Subclasses must implement read_text().')


class TxtStatementReader(StatementReader):
    def read_text(self, file):
        return file.read().decode('utf-8', errors='ignore')


class PdfStatementReader(StatementReader):
    def read_text(self, file):
        reader = pypdf.PdfReader(file)
        return '\n'.join(page.extract_text() or '' for page in reader.pages)


class DocxStatementReader(StatementReader):
    def read_text(self, file):
        document = docx.Document(file)
        return '\n'.join(paragraph.text for paragraph in document.paragraphs)


READERS = {
    '.txt': TxtStatementReader(),
    '.pdf': PdfStatementReader(),
    '.docx': DocxStatementReader(),
}


def get_reader(filename):
    extension = os.path.splitext(filename)[1].lower()
    reader = READERS.get(extension)

    if reader is None:
        raise ValueError('Unsupported file type.')

    return reader


def count_text(text):
    return len(text.strip()), len(text.split())