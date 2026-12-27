"""Create deterministic demo users and posts for Project3.

The command is safe to re-run: it does not overwrite existing accounts or
posts. Passwords are set only when an account is first created.
"""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from blogs.models import BlogPost


DEMO_USERS = [
    {
        "username": "admin",
        "password": "BlogAdmin!2026",
        "email": "admin@project3.example",
        "first_name": "Ada",
        "last_name": "Admin",
        "is_staff": True,
        "is_superuser": True,
    },
    {
        "username": "alice",
        "password": "BlogUser!2026",
        "email": "alice@project3.example",
        "first_name": "Alice",
        "last_name": "Writer",
        "is_staff": False,
        "is_superuser": False,
    },
    {
        "username": "bob",
        "password": "BlogUser!2026",
        "email": "bob@project3.example",
        "first_name": "Bob",
        "last_name": "Reader",
        "is_staff": False,
        "is_superuser": False,
    },
]

DEMO_POSTS = [
    {
        "author": "admin",
        "days_ago": 4,
        "title": "Welcome to Project3",
        "text": (
            "Project3 began as a small exercise: build a blog where anyone can read, "
            "but only members can write.\n\n"
            "Every post on this page is public. Creating a post requires a signed-in "
            "account, and editing a post is limited to the person who wrote it. That is "
            "the whole idea — a quiet, readable space with clear ownership.\n\n"
            "Use the links in the header to log in, then try writing a story of your own."
        ),
    },
    {
        "author": "alice",
        "days_ago": 3,
        "title": "Why a blog still matters",
        "text": (
            "A blog is a slower kind of internet. No algorithm decides what comes next; "
            "you finish a thought before you publish it.\n\n"
            "That pace is useful. It gives an idea room to become a paragraph, and a "
            "paragraph room to become something you actually mean.\n\n"
            "This one is public on purpose. Anyone can read it, and that is part of the "
            "bargain."
        ),
    },
    {
        "author": "bob",
        "days_ago": 2,
        "title": "Small habits for clearer writing",
        "text": (
            "Good posts rarely arrive in one go. They start as a note, get shorter, and "
            "then get clearer.\n\n"
            "I keep three questions nearby: What is the one point? Who needs to hear it? "
            "What can go? Most of my editing is answering the third question.\n\n"
            "If you are new here, start with a single scene. You can add the argument "
            "after."
        ),
    },
    {
        "author": "admin",
        "days_ago": 1,
        "title": "A note on public reading",
        "text": (
            "The reading side of this blog is deliberately open. You do not need an "
            "account to browse, and no post hides behind a login screen.\n\n"
            "Writing is different. Every post is tied to the member who created it, and "
            "the edit page checks that ownership before it touches the form.\n\n"
            "That split — public reading, protected writing — is the feature. Try it: "
            "read a few posts, then sign in and publish your own."
        ),
    },
]


class Command(BaseCommand):
    help = "Seed Project3 with demo users (admin, alice, bob) and four public posts."

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        users = {}
        created_users = []
        existing_users = []

        for spec in DEMO_USERS:
            username = spec["username"]
            user = User.objects.filter(username=username).first()
            if user is None:
                user = User(
                    username=username,
                    email=spec["email"],
                    first_name=spec["first_name"],
                    last_name=spec["last_name"],
                    is_staff=spec["is_staff"],
                    is_superuser=spec["is_superuser"],
                )
                user.set_password(spec["password"])
                user.save()
                created_users.append(username)
            else:
                existing_users.append(username)
            users[username] = user

        now = timezone.now()
        created_posts = []
        existing_posts = 0

        for spec in DEMO_POSTS:
            post, created = BlogPost.objects.get_or_create(
                owner=users[spec["author"]],
                title=spec["title"],
                defaults={"text": spec["text"]},
            )
            if created:
                # auto_now_add ignores a caller-supplied date, so backdate the
                # freshly inserted row to make the demo feed chronological.
                BlogPost.objects.filter(pk=post.pk).update(
                    date_added=now - timedelta(days=spec["days_ago"])
                )
                created_posts.append(spec["title"])
            else:
                existing_posts += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Users created: {len(created_users)} "
                f"({', '.join(created_users) or 'none'}); already present: "
                f"{', '.join(existing_users) or 'none'}."
            )
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Posts created: {len(created_posts)}; already present: {existing_posts}."
            )
        )
        self.stdout.write("")
        self.stdout.write(
            "Local demo logins (passwords are set only when an account is first created):"
        )
        self.stdout.write("  admin / BlogAdmin!2026  (superuser; /admin/ is available)")
        self.stdout.write("  alice / BlogUser!2026")
        self.stdout.write("  bob   / BlogUser!2026")
        self.stdout.write("")
        self.stdout.write(
            "If you are reusing an existing database, those usernames keep their "
            "current passwords."
        )
