import pymupdf

from django.test import SimpleTestCase
from django.core.files.uploadedfile import SimpleUploadedFile

from .forms import DocumentUploadForm


class DocumentUploadSecurityTests(SimpleTestCase):

    def create_pdf(self, encrypted=False):

        with pymupdf.open() as pdf:

            page = pdf.new_page()

            page.insert_text(
                (72, 72),
                "TrustVault Upload Security Test"
            )

            if encrypted:
                return pdf.tobytes(
                    encryption=pymupdf.PDF_ENCRYPT_AES_256,
                    owner_pw="OwnerPassword123",
                    user_pw="UserPassword123"
                )

            return pdf.tobytes()

    def create_form(self, filename, content):

        uploaded_file = SimpleUploadedFile(
            filename,
            content,
            content_type="application/pdf"
        )

        return DocumentUploadForm(
            data={
                "title": "Security Test Document"
            },
            files={
                "file": uploaded_file
            }
        )

    # TEST 1: Valid PDF

    def test_valid_pdf_is_accepted(self):

        form = self.create_form(
            "valid.pdf",
            self.create_pdf()
        )

        self.assertTrue(form.is_valid(), form.errors)

    # TEST 2: Empty file

    def test_empty_file_is_rejected(self):

        form = self.create_form(
            "empty.pdf",
            b""
        )

        self.assertFalse(form.is_valid())
        self.assertIn("file", form.errors)

    # TEST 3: Oversized file

    def test_oversized_file_is_rejected(self):

        content = b"%PDF-" + b"A" * (10 * 1024 * 1024)

        form = self.create_form(
            "oversized.pdf",
            content
        )

        self.assertFalse(form.is_valid())
        self.assertIn("file", form.errors)

    # TEST 4: Invalid extension

    def test_non_pdf_extension_is_rejected(self):

        form = self.create_form(
            "document.txt",
            self.create_pdf()
        )

        self.assertFalse(form.is_valid())
        self.assertIn("file", form.errors)

    # TEST 5: Fake PDF

    def test_fake_pdf_is_rejected(self):

        form = self.create_form(
            "fake.pdf",
            b"This is not a real PDF document."
        )

        self.assertFalse(form.is_valid())
        self.assertIn("file", form.errors)

    # TEST 6: Corrupted PDF

    def test_corrupted_pdf_is_rejected(self):

        form = self.create_form(
            "corrupted.pdf",
            b"%PDF-1.7\nInvalid PDF content"
        )

        self.assertFalse(form.is_valid())
        self.assertIn("file", form.errors)

    # TEST 7: Password-protected PDF

    def test_encrypted_pdf_is_rejected(self):

        form = self.create_form(
            "encrypted.pdf",
            self.create_pdf(encrypted=True)
        )

        self.assertFalse(form.is_valid())
        self.assertIn("file", form.errors)

    # TEST 8: Uppercase PDF extension

    def test_uppercase_pdf_extension_is_accepted(self):

        form = self.create_form(
            "document.PDF",
            self.create_pdf()
        )

        self.assertTrue(form.is_valid(), form.errors)