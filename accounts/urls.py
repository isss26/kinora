from django.urls import path
from notifications.views import NotificationSettingsView
from . import views

urlpatterns = [
    path('register/', views.RegisterView.as_view(), name='register'),
    path('verify/', views.VerifyEmailView.as_view(), name='verify_email'),
    path('verify/resend/', views.ResendCodeView.as_view(), name='resend_code'),
    path('login/', views.LoginView.as_view(), name='login'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    path('profile/', views.ProfileView.as_view(), name='profile'),
    path('profile/edit/', views.ProfileEditView.as_view(), name='profile_edit'),
    path('change-password/', views.ChangePasswordView.as_view(), name='change_password'),
    path('password/code/send/', views.PasswordCodeSendView.as_view(), name='password_code_send'),
    path('password/code/', views.PasswordCodeVerifyView.as_view(), name='password_code_verify'),
    path('password/code/resend/', views.PasswordCodeResendView.as_view(), name='password_code_resend'),
    path('password/new/', views.PasswordNewView.as_view(), name='password_new'),
    path('notifications/', NotificationSettingsView.as_view(), name='notification_settings'),
    path('password-reset/', views.ForgotPasswordView.as_view(), name='password_reset'),
    path('password-reset/code/', views.ResetCodeView.as_view(), name='password_reset_code'),
    path('password-reset/resend/', views.ResetResendView.as_view(), name='password_reset_resend'),
    path('password-reset/new/', views.ResetNewView.as_view(), name='password_reset_new'),
]
