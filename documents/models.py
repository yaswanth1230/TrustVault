import uuid

from django.db import models
from django.conf import settings


def private_file_path(instance, filename):
    return f'documents/{uuid.uuid4().hex}'


class Document(models.Model):

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='owned_documents'
    )

    title = models.CharField(max_length=255)

    file = models.FileField(
        upload_to=private_file_path
    )

    uploaded_at = models.DateTimeField(
        auto_now_add=True
    )

    is_deleted = models.BooleanField(
        default=False
    )

    def __str__(self):
        return self.title


class DocumentPermission(models.Model):

    PERMISSION_CHOICES = [
        ('view', 'View Only'),
        ('download', 'View and Download'),
    ]

    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name='permissions'
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='shared_documents'
    )

    permission = models.CharField(
        max_length=10,
        choices=PERMISSION_CHOICES
    )

    granted_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['document', 'user'],
                name='unique_document_permission'
            ),
            models.CheckConstraint(
                condition=models.Q(
                    permission__in=['view', 'download']
                ),
                name='valid_document_permission'
            ),
        ]


class StoredPDF(models.Model):
    name = models.CharField(
        max_length=255,
        primary_key=True
    )
    content = models.BinaryField()
    size = models.PositiveIntegerField()
