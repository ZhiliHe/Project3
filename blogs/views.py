from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from .forms import BlogPostCreateForm, BlogPostEditForm, SignupForm
from .models import BlogPost


def home(request):
    """Public home page: every post, newest first."""
    posts = BlogPost.objects.select_related("owner").all()
    return render(
        request,
        "blogs/home.html",
        {"posts": posts, "post_count": posts.count()},
    )


def post_detail(request, pk):
    """Public detail page for a single post."""
    post = get_object_or_404(
        BlogPost.objects.select_related("owner"),
        pk=pk,
    )
    return render(request, "blogs/post_detail.html", {"post": post})


@login_required
def post_create(request):
    """Create a post as the signed-in user (19-5 protection)."""
    if request.method == "POST":
        form = BlogPostCreateForm(request.POST)
        if form.is_valid():
            post = form.save(commit=False)
            post.owner = request.user
            post.save()
            messages.success(request, "Your post has been published.")
            return redirect(post)
    else:
        form = BlogPostCreateForm()
    return render(
        request,
        "blogs/post_form.html",
        {"form": form, "post": None},
    )


@login_required
def post_edit(request, pk):
    """Edit only a post that belongs to the signed-in user.

    The ownership check happens before the form is instantiated, so a
    non-owner never gets to bind or validate a submitted edit (19-5).
    """
    post = get_object_or_404(
        BlogPost.objects.select_related("owner"),
        pk=pk,
    )
    if post.owner_id != request.user.id:
        raise PermissionDenied("You can only edit posts that you wrote.")

    if request.method == "POST":
        form = BlogPostEditForm(request.POST, instance=post)
        if form.is_valid():
            form.save()
            messages.success(request, "Your changes have been saved.")
            return redirect(post)
    else:
        form = BlogPostEditForm(instance=post)
    return render(
        request,
        "blogs/post_form.html",
        {"form": form, "post": post},
    )


def signup(request):
    """Register a new author account and sign the user in immediately."""
    if request.user.is_authenticated:
        return redirect("blogs:home")

    if request.method == "POST":
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(
                request,
                user,
                backend="django.contrib.auth.backends.ModelBackend",
            )
            messages.success(
                request,
                "Welcome to Project3. Your writer account is ready.",
            )
            return redirect("blogs:home")
    else:
        form = SignupForm()
    return render(request, "registration/signup.html", {"form": form})


def permission_denied(request, exception=None):
    """Friendly, non-leaky 403 page for owner-only authoring violations."""
    return render(request, "403.html", status=403)
