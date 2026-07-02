from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("result/<int:pk>/", views.result, name="result"),
    path("journal/", views.journal, name="journal"),
    path("login/", views.login_view, name="login"),
    path("signup/", views.signup_view, name="signup"),
    path("logout/", views.logout_view, name="logout"),
    path("profile/", views.profile, name="profile"),
]
