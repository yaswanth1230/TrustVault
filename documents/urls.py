from django.urls import path
from . import views


urlpatterns = [

    path(
        'upload/',
        views.upload_document,
        name='upload_document'
    ),

    path(
        '<uuid:document_id>/preview/',
        views.preview_document,
        name='preview_document'
    ),

    path(
        '<uuid:document_id>/preview/<int:page_number>/',
        views.preview_page,
        name='preview_page'
    ),

    path(
        '<uuid:document_id>/download/',
        views.download_document,
        name='download_document'
    ),

    path(
        '<uuid:document_id>/share/',
        views.share_document,
        name='share_document'
    ),
    path(
        '<uuid:document_id>/revoke/<int:permission_id>/',
        views.revoke_access,
        name='revoke_access'
    ),
    path(
        '<uuid:document_id>/delete/',
        views.delete_document,
        name='delete_document'
    ),
]