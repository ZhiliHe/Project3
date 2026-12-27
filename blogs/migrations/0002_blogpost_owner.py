# Protected Blog milestone (task 19-5): connect every post to a user.
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def assign_legacy_owner(apps, schema_editor):
    """Give posts created before 19-5 a real author instead of null.

    A fresh database has no rows here, so no extra account is created. For an
    upgraded database we prefer an existing superuser, then any existing user,
    and only create an unusable-password placeholder as a last resort.
    """
    BlogPost = apps.get_model("blogs", "BlogPost")
    if not BlogPost.objects.filter(owner__isnull=True).exists():
        return

    app_label, model_name = settings.AUTH_USER_MODEL.split(".")
    User = apps.get_model(app_label, model_name)

    owner = (
        User.objects.filter(is_superuser=True).order_by("pk").first()
        or User.objects.order_by("pk").first()
    )
    if owner is None:
        owner = User.objects.create(username="legacy_author", password="!")
    BlogPost.objects.filter(owner__isnull=True).update(owner=owner)


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("blogs", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="blogpost",
            name="owner",
            field=models.ForeignKey(
                blank=True,
                help_text="The registered user who wrote this post.",
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="blog_posts",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.RunPython(assign_legacy_owner, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="blogpost",
            name="owner",
            field=models.ForeignKey(
                help_text="The registered user who wrote this post.",
                on_delete=django.db.models.deletion.CASCADE,
                related_name="blog_posts",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
    ]
