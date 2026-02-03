from shared.views import *
from django.urls import path

urlpatterns = [
    path('signup/', SignUpView.as_view()),
    path('code_verify/', VerifyCode.as_view()),
    path('resend_code/', ResendVerifyCode.as_view()),
    path('user_change_info/', UserChangeView.as_view()),
    path('user_change_photo/', UserPhotoView.as_view()),
    path("login/", LoginView.as_view()),

]