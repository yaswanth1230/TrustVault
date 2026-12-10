from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible


@deconstructible
class DatabasePDFStorage(Storage):

    def _open(self, name, mode="rb"):
        from .models import StoredPDF

        try:
            stored = StoredPDF.objects.get(pk=name)
        except StoredPDF.DoesNotExist:
            raise FileNotFoundError(name)

        return ContentFile(
            bytes(stored.content),
            name=name
        )

    def _save(self, name, content):
        from .models import StoredPDF

        data = content.read()

        if len(data) > 10 * 1024 * 1024:
            raise ValueError("PDF exceeds 10 MB limit")

        StoredPDF.objects.create(
            name=name,
            content=data,
            size=len(data)
        )

        return name

    def exists(self, name):
        from .models import StoredPDF

        return StoredPDF.objects.filter(
            pk=name
        ).exists()

    def size(self, name):
        from .models import StoredPDF

        return StoredPDF.objects.values_list(
            "size", flat=True
        ).get(pk=name)

    def delete(self, name):
        from .models import StoredPDF

        StoredPDF.objects.filter(pk=name).delete()

    def url(self, name):
        raise NotImplementedError(
            "Private documents have no public URL"
        )
