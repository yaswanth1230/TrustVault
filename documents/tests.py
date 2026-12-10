import tempfile

import pymupdf

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings, Client
from django.urls import reverse

from .models import Document, DocumentPermission
from audit.models import AuditLog


User = get_user_model()


class DocumentSecurityTests(TestCase):

    def setUp(self):

        self.temp_media = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_media.cleanup)

        self.settings_override = override_settings(
            MEDIA_ROOT=self.temp_media.name,
            SECURE_SSL_REDIRECT=False
        )

        self.settings_override.enable()
        self.addCleanup(self.settings_override.disable)

        self.owner = User.objects.create_user(
            username='test_owner',
            password='TestPassword@123'
        )

        self.viewer = User.objects.create_user(
            username='test_viewer',
            password='TestPassword@123'
        )

        self.outsider = User.objects.create_user(
            username='test_outsider',
            password='TestPassword@123'
        )

        with pymupdf.open() as pdf:
            page = pdf.new_page()
            page.insert_text(
                (72, 72),
                'TrustVault Security Test'
            )
            self.pdf_data = pdf.tobytes()

        self.document = Document.objects.create(
            owner=self.owner,
            title='Security Test Document',
            file=SimpleUploadedFile(
                'test.pdf',
                self.pdf_data,
                content_type='application/pdf'
            )
        )

        self.preview_url = reverse(
            'preview_document',
            args=[self.document.id]
        )

        self.download_url = reverse(
            'download_document',
            args=[self.document.id]
        )

        self.page_url = reverse(
            'preview_page',
            args=[self.document.id, 1]
        )

        self.share_url = reverse(
            'share_document',
            args=[self.document.id]
        )

        self.delete_url = reverse(
            'delete_document',
            args=[self.document.id]
        )


    def grant_permission(self, permission):

        return DocumentPermission.objects.create(
            document=self.document,
            user=self.viewer,
            permission=permission
        )


    def test_anonymous_access_blocked(self):

        for url in [
            self.preview_url,
            self.download_url,
            self.page_url,
            self.share_url
        ]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn(
                    reverse('login'),
                    response.url
                )


    def test_owner_can_preview(self):

        self.client.force_login(self.owner)

        response = self.client.get(self.preview_url)

        self.assertEqual(response.status_code, 200)


    def test_owner_can_download(self):

        self.client.force_login(self.owner)

        response = self.client.get(self.download_url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response['Content-Type'],
            'application/pdf'
        )

        self.assertEqual(
            b''.join(response.streaming_content),
            self.pdf_data
        )


    def test_owner_can_render_pdf_page(self):

        self.client.force_login(self.owner)

        response = self.client.get(self.page_url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response['Content-Type'],
            'image/png'
        )


    def test_outsider_cannot_preview(self):

        self.client.force_login(self.outsider)

        response = self.client.get(self.preview_url)

        self.assertEqual(response.status_code, 404)


    def test_outsider_cannot_download(self):

        self.client.force_login(self.outsider)

        response = self.client.get(self.download_url)

        self.assertEqual(response.status_code, 404)


    def test_outsider_cannot_render_page(self):

        self.client.force_login(self.outsider)

        response = self.client.get(self.page_url)

        self.assertEqual(response.status_code, 404)


    def test_view_permission_allows_preview(self):

        self.grant_permission('view')

        self.client.force_login(self.viewer)

        response = self.client.get(self.preview_url)

        self.assertEqual(response.status_code, 200)


    def test_view_permission_allows_page_rendering(self):

        self.grant_permission('view')

        self.client.force_login(self.viewer)

        response = self.client.get(self.page_url)

        self.assertEqual(response.status_code, 200)


    def test_view_permission_blocks_download(self):

        self.grant_permission('view')

        self.client.force_login(self.viewer)

        response = self.client.get(self.download_url)

        self.assertEqual(response.status_code, 404)


    def test_download_permission_allows_download(self):

        self.grant_permission('download')

        self.client.force_login(self.viewer)

        response = self.client.get(self.download_url)

        self.assertEqual(response.status_code, 200)

        response.close()


    def test_download_permission_allows_preview(self):

        self.grant_permission('download')

        self.client.force_login(self.viewer)

        response = self.client.get(self.preview_url)

        self.assertEqual(response.status_code, 200)


    def test_non_owner_cannot_share(self):

        self.grant_permission('download')

        self.client.force_login(self.viewer)

        response = self.client.post(
            self.share_url,
            {
                'username': self.outsider.username,
                'permission': 'download'
            }
        )

        self.assertEqual(response.status_code, 404)

        self.assertFalse(
            DocumentPermission.objects.filter(
                document=self.document,
                user=self.outsider
            ).exists()
        )


    def test_owner_can_share(self):

        self.client.force_login(self.owner)

        response = self.client.post(
            self.share_url,
            {
                'username': self.viewer.username,
                'permission': 'view'
            }
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            DocumentPermission.objects.filter(
                document=self.document,
                user=self.viewer,
                permission='view'
            ).exists()
        )


    def test_owner_can_change_permission(self):

        self.grant_permission('view')

        self.client.force_login(self.owner)

        response = self.client.post(
            self.share_url,
            {
                'username': self.viewer.username,
                'permission': 'download'
            }
        )

        self.assertEqual(response.status_code, 302)

        permission = DocumentPermission.objects.get(
            document=self.document,
            user=self.viewer
        )

        self.assertEqual(
            permission.permission,
            'download'
        )


    def test_revoked_access_is_blocked(self):

        permission = self.grant_permission('download')

        self.client.force_login(self.owner)

        revoke_url = reverse(
            'revoke_access',
            args=[self.document.id, permission.id]
        )

        response = self.client.post(revoke_url)

        self.assertEqual(response.status_code, 302)

        self.assertFalse(
            DocumentPermission.objects.filter(
                id=permission.id
            ).exists()
        )

        self.client.force_login(self.viewer)

        for url in [
            self.preview_url,
            self.download_url,
            self.page_url
        ]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 404)


    def test_non_owner_cannot_delete(self):

        self.grant_permission('download')

        self.client.force_login(self.viewer)

        response = self.client.post(self.delete_url)

        self.assertEqual(response.status_code, 404)

        self.document.refresh_from_db()

        self.assertFalse(self.document.is_deleted)


    def test_owner_can_soft_delete(self):

        self.client.force_login(self.owner)

        response = self.client.post(self.delete_url)

        self.assertEqual(response.status_code, 302)

        self.document.refresh_from_db()

        self.assertTrue(self.document.is_deleted)


    def test_deleted_document_cannot_be_accessed(self):

        self.grant_permission('download')

        self.document.is_deleted = True

        self.document.save(
            update_fields=['is_deleted']
        )

        for user in [self.owner, self.viewer]:

            self.client.force_login(user)

            for url in [
                self.preview_url,
                self.download_url,
                self.page_url
            ]:
                with self.subTest(user=user, url=url):
                    response = self.client.get(url)
                    self.assertEqual(response.status_code, 404)


    def test_delete_requires_post(self):

        self.client.force_login(self.owner)

        response = self.client.get(self.delete_url)

        self.assertEqual(response.status_code, 405)

        self.document.refresh_from_db()

        self.assertFalse(self.document.is_deleted)


    def test_revoke_requires_post(self):

        permission = self.grant_permission('view')

        self.client.force_login(self.owner)

        revoke_url = reverse(
            'revoke_access',
            args=[self.document.id, permission.id]
        )

        response = self.client.get(revoke_url)

        self.assertEqual(response.status_code, 405)

        self.assertTrue(
            DocumentPermission.objects.filter(
                id=permission.id
            ).exists()
        )


    def test_unauthorized_access_is_logged(self):

        self.client.force_login(self.outsider)

        self.client.get(self.download_url)

        self.assertTrue(
            AuditLog.objects.filter(
                user=self.outsider,
                document=self.document,
                action='access_denied'
            ).exists()
        )


    def test_download_is_logged(self):

        self.client.force_login(self.owner)

        response = self.client.get(self.download_url)

        response.close()

        self.assertTrue(
            AuditLog.objects.filter(
                user=self.owner,
                document=self.document,
                action='download'
            ).exists()
        )


    def test_private_file_direct_access_blocked(self):

        self.client.force_login(self.outsider)

        for prefix in [
            '/private_uploads/',
            '/media/',
            '/'
        ]:

            url = prefix + self.document.file.name

            with self.subTest(url=url):

                response = self.client.get(url)

                self.assertEqual(response.status_code, 404)


    def test_preview_cache_protection(self):

        self.client.force_login(self.owner)

        response = self.client.get(self.preview_url)

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            'no-store',
            response['Cache-Control']
        )


    def test_delete_without_csrf_is_blocked(self):

        csrf_client = Client(
            enforce_csrf_checks=True
        )

        csrf_client.force_login(self.owner)

        response = csrf_client.post(self.delete_url)

        self.assertEqual(response.status_code, 403)

        self.document.refresh_from_db()

        self.assertFalse(self.document.is_deleted)