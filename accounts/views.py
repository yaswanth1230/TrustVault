from django.shortcuts import render, redirect
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.views.decorators.cache import never_cache
from django.db.models import Q

from audit.models import AuditLog
from documents.models import Document, DocumentPermission


@require_http_methods(["GET", "POST"])
def signup(request):

    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':

        form = UserCreationForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect('login')

    else:
        form = UserCreationForm()

    return render(
        request,
        'accounts/signup.html',
        {'form': form}
    )


@login_required
@never_cache
def dashboard(request):

    owned_documents = Document.objects.filter(
        owner=request.user,
        is_deleted=False
    ).order_by('-uploaded_at')

    shared_documents = DocumentPermission.objects.filter(
        user=request.user,
        document__is_deleted=False,
        permission__in=['view', 'download']
    ).select_related(
        'document',
        'document__owner'
    ).order_by('-granted_at')

    activity_logs = AuditLog.objects.filter(
        Q(user=request.user) |
        Q(document__owner=request.user)
    ).select_related(
        'user',
        'document'
    ).order_by('-timestamp', '-id')

    return render(
        request,
        'accounts/dashboard.html',
        {
            'owned_documents': owned_documents,
            'shared_documents': shared_documents,
            'activity_logs': activity_logs,
            'recent_activity': activity_logs[:5],
            'total_documents': owned_documents.count(),
            'total_shared': shared_documents.count(),
            'active_shares': DocumentPermission.objects.filter(
                document__owner=request.user,
                document__is_deleted=False,
                permission__in=['view', 'download']
            ).count(),
            'total_downloads': activity_logs.filter(
                action='download',
                document__owner=request.user
            ).count()
        }
    )