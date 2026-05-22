from django.urls import path

from .views import (
    check_username_view,
    login_view,
    logout_view,
    me_view,
    mypage_view,
    signup_view,
)


urlpatterns = [
    path("check-username/", check_username_view, name="check_username"),
    path("signup/", signup_view, name="signup"),
    path("login/", login_view, name="login"),
    path("logout/", logout_view, name="logout"),
    path("me/", me_view, name="me"),
    path("mypage/", mypage_view, name="mypage"),
]
