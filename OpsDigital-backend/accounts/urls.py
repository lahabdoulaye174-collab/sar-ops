from django.urls import path

from . import views

urlpatterns = [
    path('login/', views.AuthLoginView.as_view(), name='auth_login'),
    path('forgot-password/', views.ForgotPasswordView.as_view(), name='auth_forgot_password'),
    path('verify-otp/', views.VerifyOTPView.as_view(), name='auth_verify_otp'),
    path('reset-password/', views.ResetPasswordView.as_view(), name='auth_reset_password'),
    path('refresh/', views.AuthRefreshView.as_view(), name='auth_refresh'),
    path('register/', views.AuthRegisterView.as_view(), name='auth_register'),
    path('me/', views.AuthMeView.as_view(), name='auth_me'),
    path('change-password/', views.AuthChangePasswordView.as_view(), name='auth_change_password'),
    # Admin endpoints
    path('admin/users/', views.AdminUsersView.as_view(), name='admin_users'),
    path('admin/users/<int:user_id>/toggle-active/', views.AdminUserToggleActiveView.as_view(), name='admin_user_toggle_active'),
]
