from django.urls import path
from rest_framework.routers import DefaultRouter
from . import views

app_name = 'absent'

router = DefaultRouter(trailing_slash=False)  # trailing_slash=False 不加斜线
router.register('absent', views.AbsentViewSet, basename='absent')
urlpatterns = [
                  path('type', views.AbsentTypeView.as_view(), name='absentTypes'),
                  path('responder', views.ResponderView.as_view(), name='getResponder'),
              ] + router.urls
