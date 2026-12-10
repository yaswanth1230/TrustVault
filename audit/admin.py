from django.contrib import admin

from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'user',
        'action',
        'document',
        'timestamp'
    )

    list_filter = (
        'action',
        'timestamp'
    )

    search_fields = (
        'user__username',
        'document__title',
        'description'
    )

    readonly_fields = (
        'user',
        'document',
        'action',
        'description',
        'ip_address',
        'timestamp',
        'previous_hash',
        'entry_hash'
    )

    actions = None

    def has_add_permission(self, request):
        return False

    def has_change_permission(
        self, request, obj=None
    ):
        return False

    def has_delete_permission(
        self, request, obj=None
    ):
        return False