from django.urls import path
from . import views
from rest_framework.routers import DefaultRouter

app_name = "staff"
router = DefaultRouter(trailing_slash=False)
router.register('staff', views.StaffViewSet, basename='staff_view_set')

urlpatterns = [
    path('departments', views.DepartmentListView.as_view(), name='departments'),
    path('active', views.ActiveStaffView.as_view(), name='active_staff'),
    path('download', views.StaffDownloadView.as_view(), name='staff_download'),
    path('upload', views.StaffUploadView.as_view(), name='staff_upload'),
    path('test/celery', views.TestCeleryView.as_view(), name='test_celery'),
] + router.urls
