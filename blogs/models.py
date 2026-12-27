from django.conf import settings
from django.db import models
from django.urls import reverse


class BlogPost(models.Model):
    """A public blog post that always belongs to one registered user."""

    title = models.CharField(max_length=200)
    text = models.TextField()
    date_added = models.DateTimeField(auto_now_add=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="blog_posts",
        help_text="The registered user who wrote this post.",
    )

    class Meta:
        # The home page presents the newest post first. The primary key is a
        # deterministic tie-breaker when two posts share a timestamp.
        ordering = ["-date_added", "-pk"]
        verbose_name = "blog post"
        verbose_name_plural = "blog posts"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("blogs:post_detail", args=[self.pk])
