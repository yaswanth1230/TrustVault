import pymupdf

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.views.decorators.cache import never_cache
from django.http import FileResponse, HttpResponse, Http404

from .forms import DocumentUploadForm, DocumentShareForm
from .models import Document, DocumentPermission
from audit.utils import log_activity
from django.db import transaction

@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def upload_document(request):

    if request.method == 'POST':

        form = DocumentUploadForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            document = form.save(commit=False)
            document.owner = request.user
            document.save()

            log_activity(
                request=request,
                action='upload',
                document=document,
                description='Document uploaded successfully.'
            )

            return redirect('dashboard')

    else:
        form = DocumentUploadForm()

    return render(
        request,
        'documents/upload.html',
        {'form': form}
    )



def can_access(user, document, download=False):

    if document.owner_id == user.id:
        return True

    permissions = DocumentPermission.objects.filter(
        document=document,
        user=user
    )

    if download:
        return permissions.filter(
            permission='download'
        ).exists()

    return permissions.filter(
        permission__in=['view', 'download']
    ).exists()


@login_required
@require_http_methods(["GET"])
@never_cache
def preview_document(request, document_id):

    document = get_object_or_404(
        Document,
        id=document_id,
        is_deleted=False
    )

    if not can_access(request.user, document):
        log_activity(
            request=request,
            action='access_denied',
            document=document,
            description='Unauthorized document preview attempt.'
        )
        raise Http404("Document not found")

    try:
        with document.file.open('rb') as file:
            with pymupdf.open(
                stream=file.read(),
                filetype="pdf"
            ) as pdf:

                total_pages = len(pdf)

    except (OSError, RuntimeError, ValueError):
        return HttpResponse(
            "Unable to open PDF.",
            status=400
        )
    log_activity(
        request=request,
        action='view',
        document=document,
        description='Document preview opened successfully.'
    )

    return render(
        request,
        'documents/preview.html',
        {
            'document': document,
            'total_pages': total_pages,
            'can_download': can_access(
                request.user,
                document,
                download=True
            )
        }
    )


@login_required
@require_http_methods(["GET"])
@never_cache
def preview_page(request, document_id, page_number):

    document = get_object_or_404(
        Document,
        id=document_id,
        is_deleted=False
    )

    if not can_access(request.user, document):
        log_activity(
            request=request,
            action='access_denied',
            document=document,
            description='Unauthorized PDF page access attempt.'
        )
        raise Http404("Document not found")

    try:
        with document.file.open('rb') as file:
            with pymupdf.open(
                stream=file.read(),
                filetype="pdf"
            ) as pdf:

                if page_number < 1 or page_number > len(pdf):
                    raise Http404("Page not found")

                page = pdf[page_number - 1]

                scale = min(
                    1.5,
                    1600 / max(
                        page.rect.width,
                        page.rect.height,
                        1
                    )
                )

                pixmap = page.get_pixmap(
                    matrix=pymupdf.Matrix(scale, scale)
                )

                image_data = pixmap.tobytes("png")

                log_activity(
                    request=request,
                    action='view',
                    document=document,
                    description=f'PDF page {page_number} viewed.'
                )

                return HttpResponse(
                    image_data,
                    content_type="image/png"
                )

    except (OSError, RuntimeError, ValueError):
        return HttpResponse(
            "Unable to render PDF.",
            status=400
        )


@login_required
@require_http_methods(["GET"])
@never_cache
def download_document(request, document_id):

    document = get_object_or_404(
        Document,
        id=document_id,
        is_deleted=False
    )

    if not can_access(
        request.user,
        document,
        download=True
    ):
        log_activity(
            request=request,
            action='access_denied',
            document=document,
            description='Unauthorized document download attempt.'
        )
        raise Http404("Document not found")

    try:
        file = document.file.open('rb')
    except OSError:
        raise Http404("File not found")
    log_activity(
        request=request,
        action='download',
        document=document,
        description='Document download initiated successfully.'
    )

    return FileResponse(
        file,
        as_attachment=True,
        filename=f"{document.id}.pdf",
        content_type="application/pdf"
    )


@login_required
@require_http_methods(["GET", "POST"])
@never_cache
@transaction.atomic
def share_document(request, document_id):

    document = get_object_or_404(
        Document,
        id=document_id,
        owner=request.user,
        is_deleted=False
    )

    if request.method == 'POST':

        form = DocumentShareForm(
            request.POST,
            owner=request.user
        )

        if form.is_valid():

            permission, created = DocumentPermission.objects.update_or_create(
                document=document,
                user=form.cleaned_data['username'],
                defaults={
                    'permission': form.cleaned_data['permission']
                }
            )

            log_activity(
                request=request,
                action='share' if created else 'permission_change',
                document=document,
                description=(
                    f"Access granted or updated for {permission.user.username}. "
                    f"Permission: {permission.get_permission_display()}."
                )
            )

            return redirect('dashboard')

    else:

        form = DocumentShareForm(
            owner=request.user
        )

    permissions = document.permissions.select_related(
        'user'
    ).order_by('-granted_at')

    return render(
        request,
        'documents/share.html',
        {
            'document': document,
            'form': form,
            'permissions': permissions
        }
    )


@login_required
@require_http_methods(["POST"])
@never_cache
@transaction.atomic
def revoke_access(request, document_id, permission_id):

    document = get_object_or_404(
        Document,
        id=document_id,
        owner=request.user,
        is_deleted=False
    )

    permission = get_object_or_404(
        DocumentPermission,
        id=permission_id,
        document=document
    )

    revoked_username = permission.user.username
    revoked_permission = permission.get_permission_display()

    permission.delete()

    log_activity(
        request=request,
        action='revoke',
        document=document,
        description=f"Access revoked for {revoked_username}. Previous permission: {revoked_permission}."
    )

    return redirect(
        'share_document',
        document_id=document.id
    )


@login_required
@require_http_methods(["POST"])
@never_cache
@transaction.atomic
def delete_document(request, document_id):

    document = get_object_or_404(
        Document,
        id=document_id,
        owner=request.user,
        is_deleted=False
    )

    document.is_deleted = True
    document.save(update_fields=['is_deleted'])

    log_activity(
        request=request,
        action='delete',
        document=document,
        description=f"Document '{document.title}' was soft deleted."
    )

    return redirect('dashboard')