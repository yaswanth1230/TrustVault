import pymupdf

from django import forms
from django.contrib.auth import get_user_model
from .models import Document, DocumentPermission


User = get_user_model()


class DocumentUploadForm(forms.ModelForm):

    class Meta:
        model = Document
        fields = ['title', 'file']

    def clean_file(self):

        file = self.cleaned_data['file']

        if file.size == 0:
            raise forms.ValidationError(
                "Empty files are not allowed."
            )

        if file.size > 10 * 1024 * 1024:
            raise forms.ValidationError(
                "File size must not exceed 10 MB."
            )

        if not file.name.lower().endswith('.pdf'):
            raise forms.ValidationError(
                "Only PDF documents are allowed."
            )

        header = file.read(5)
        file.seek(0)

        if header != b'%PDF-':
            raise forms.ValidationError(
                "Invalid PDF document."
            )

        try:
            with pymupdf.open(
                stream=file.read(),
                filetype="pdf"
            ) as pdf:

                if not pdf.is_pdf:
                    raise forms.ValidationError(
                        "Invalid PDF document."
                    )

                if pdf.needs_pass or pdf.is_encrypted:
                    raise forms.ValidationError(
                        "Password-protected PDFs are not allowed."
                    )

                if pdf.is_repaired:
                    raise forms.ValidationError(
                        "Corrupted PDF documents are not allowed."
                    )

                if pdf.page_count < 1:
                    raise forms.ValidationError(
                        "PDF must contain at least one page."
                    )

        except (RuntimeError, ValueError, OSError):
            raise forms.ValidationError(
                "Invalid or corrupted PDF document."
            )

        finally:
            file.seek(0)

        return file


class DocumentShareForm(forms.Form):

    username = forms.CharField(
        max_length=150,
        label="Share with username",
        widget=forms.TextInput(
            attrs={
                'placeholder': 'Enter username'
            }
        )
    )

    permission = forms.ChoiceField(
        choices=DocumentPermission.PERMISSION_CHOICES,
        label="Access Permission"
    )

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.owner = owner

    def clean_username(self):

        username = self.cleaned_data['username'].strip()

        try:
            user = User.objects.get(
                username=username,
                is_active=True
            )

        except User.DoesNotExist:
            raise forms.ValidationError(
                "User not found."
            )

        if user == self.owner:
            raise forms.ValidationError(
                "You cannot share a document with yourself."
            )

        return user