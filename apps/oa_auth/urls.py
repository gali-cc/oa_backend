from django.urls import path
from . import views

app_name = 'oa_auth'

urlpatterns = [
    path('login', views.LoginView.as_view(), name='login'),
    path('resetPwd', views.ResetPasswordView.as_view(), name='resetPwd'),
]