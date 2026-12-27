from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import BlogPost


class BlogPostForm(forms.ModelForm):
    """Shared validation for the two authoring forms."""

    class Meta:
        model = BlogPost
        fields = ("title", "text")
        widgets = {
            "title": forms.TextInput(
                attrs={
                    "placeholder": "A clear, inviting title",
                    "autocomplete": "off",
                }
            ),
            "text": forms.Textarea(
                attrs={
                    "placeholder": "Write your story here...",
                    "rows": 12,
                }
            ),
        }
        labels = {
            "title": "Title",
            "text": "Post",
        }

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if not title:
            raise forms.ValidationError("Please enter a title for your post.")
        return title

    def clean_text(self):
        text = self.cleaned_data["text"]
        if not text.strip():
            raise forms.ValidationError("Please write some text for your post.")
        return text.strip()


class BlogPostCreateForm(BlogPostForm):
    """Form used by the view that creates a new post (19-1)."""


class BlogPostEditForm(BlogPostForm):
    """Form used by the owner-only edit view (19-1 / 19-5)."""


class SignupForm(UserCreationForm):
    """Self-registration form for new readers who want to write."""

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ("username",)
