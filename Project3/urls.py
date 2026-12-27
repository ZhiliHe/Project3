"""URL configuration for the Project3 site."""

from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from blogs import views as blog_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path(
        "accounts/login/",
        auth_views.LoginView.as_view(
            template_name="registration/login.html",
            redirect_authenticated_user=True,
        ),
        name="login",
    ),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("accounts/signup/", blog_views.signup, name="signup"),
    path("", include("blogs.urls")),
]

# Render a friendly page for owner-only authoring violations. The view never
# reflects the exception text, so it cannot leak post or user details.
handler403 = "blogs.views.permission_denied"
