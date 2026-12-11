from django.urls import path
from django.contrib.auth import views as django_auth

from . import views, auth_views
from .forms import EmailLoginForm


urlpatterns = [
    path('', views.dashboard, name='dashboard'),

    path('signup/',
         auth_views.signup,
         name='signup'),

    path('signup/verify/',
         auth_views.verify_signup,
         name='verify_signup'),

    path('login/',
         django_auth.LoginView.as_view(
             template_name='accounts/login.html',
             authentication_form=EmailLoginForm,
             redirect_authenticated_user=True
         ),
         name='login'),

    path('logout/',
         django_auth.LogoutView.as_view(),
         name='logout'),

    path('forgot-password/',
         auth_views.forgot_password,
         name='forgot_password'),

    path('forgot-password/verify/',
         auth_views.verify_reset,
         name='verify_reset'),

    path('reset-password/',
         auth_views.reset_password,
         name='reset_password'),

    path('account/settings/',
         auth_views.account_settings,
         name='account_settings'),

    path('account/verify-email/',
         auth_views.verify_link_email,
         name='verify_link_email'),
]
