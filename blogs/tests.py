from datetime import timedelta
from io import StringIO
from urllib.parse import parse_qs, urlparse

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .forms import BlogPostCreateForm, BlogPostEditForm
from .models import BlogPost

User = get_user_model()
PASSWORD = "Stone-Lantern-47!"
# Password hashing speed is irrelevant to these tests; keep the suite fast.
FAST_PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


def _assert_login_redirect(testcase, response, next_path):
    """login_required must point at the login page and remember the target."""
    testcase.assertEqual(response.status_code, 302)
    parsed = urlparse(response["Location"])
    testcase.assertEqual(parsed.path, reverse("login"))
    testcase.assertEqual(parse_qs(parsed.query).get("next"), [next_path])


@override_settings(PASSWORD_HASHERS=FAST_PASSWORD_HASHERS)
class BlogPostModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("alice", password=PASSWORD)
        cls.post = BlogPost.objects.create(
            title="My first post",
            text="Some useful text.",
            owner=cls.user,
        )

    def test_str_returns_title(self):
        self.assertEqual(str(self.post), "My first post")

    def test_get_absolute_url(self):
        self.assertEqual(
            self.post.get_absolute_url(),
            reverse("blogs:post_detail", args=[self.post.pk]),
        )

    def test_date_added_is_set_automatically(self):
        self.assertIsNotNone(self.post.date_added)
        self.assertLessEqual(self.post.date_added, timezone.now())

    def test_default_ordering_is_newest_first(self):
        now = timezone.now()
        BlogPost.objects.filter(pk=self.post.pk).update(
            date_added=now - timedelta(days=2)
        )
        newer = BlogPost.objects.create(
            title="Newer post",
            text="Another post.",
            owner=self.user,
        )
        BlogPost.objects.filter(pk=newer.pk).update(date_added=now)
        self.assertEqual(list(BlogPost.objects.all()), [newer, self.post])

    def test_deleting_owner_deletes_owned_posts(self):
        self.user.delete()
        self.assertFalse(BlogPost.objects.filter(pk=self.post.pk).exists())


@override_settings(PASSWORD_HASHERS=FAST_PASSWORD_HASHERS)
class BlogPostFormTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("alice", password=PASSWORD)

    def test_both_authoring_forms_expose_only_title_and_text(self):
        self.assertEqual(list(BlogPostCreateForm().fields), ["title", "text"])
        self.assertEqual(list(BlogPostEditForm().fields), ["title", "text"])

    def test_owner_is_not_user_editable_through_either_form(self):
        for form_class in (BlogPostCreateForm, BlogPostEditForm):
            self.assertNotIn("owner", form_class().fields)

    def test_title_and_text_are_stripped(self):
        form = BlogPostCreateForm(
            {"title": "  A clean title  ", "text": "  A clean body.  "}
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["title"], "A clean title")
        self.assertEqual(form.cleaned_data["text"], "A clean body.")

    def test_required_fields_reject_blank_input(self):
        form = BlogPostCreateForm({"title": "   ", "text": "   "})
        self.assertFalse(form.is_valid())
        self.assertIn("title", form.errors)
        self.assertIn("text", form.errors)

    def test_title_longer_than_model_limit_is_invalid(self):
        form = BlogPostCreateForm(
            {"title": "x" * 201, "text": "Some text."}
        )
        self.assertFalse(form.is_valid())
        self.assertIn("title", form.errors)

    def test_create_form_can_build_an_unsaved_post(self):
        form = BlogPostCreateForm(
            {"title": "Draft", "text": "Draft body."}
        )
        self.assertTrue(form.is_valid(), form.errors)
        post = form.save(commit=False)
        self.assertIsInstance(post, BlogPost)
        self.assertEqual(post.title, "Draft")
        self.assertIsNone(post.pk)


@override_settings(PASSWORD_HASHERS=FAST_PASSWORD_HASHERS)
class PublicPageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alice = User.objects.create_user("alice", password=PASSWORD)
        cls.bob = User.objects.create_user("bob", password=PASSWORD)

        now = timezone.now()
        cls.oldest = BlogPost.objects.create(
            title="Oldest post", text="Oldest body.", owner=cls.alice
        )
        cls.middle = BlogPost.objects.create(
            title="Middle post", text="Middle body.", owner=cls.bob
        )
        cls.newest = BlogPost.objects.create(
            title="Newest post", text="Newest body.", owner=cls.alice
        )
        BlogPost.objects.filter(pk=cls.oldest.pk).update(
            date_added=now - timedelta(days=2)
        )
        BlogPost.objects.filter(pk=cls.middle.pk).update(
            date_added=now - timedelta(days=1)
        )
        BlogPost.objects.filter(pk=cls.newest.pk).update(date_added=now)

    def test_home_page_is_public_and_lists_every_post_newest_first(self):
        response = self.client.get(reverse("blogs:home"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            list(response.context["posts"]),
            [self.newest, self.middle, self.oldest],
        )
        self.assertEqual(response.context["post_count"], 3)
        for post in (self.oldest, self.middle, self.newest):
            self.assertContains(response, post.title)

    def test_post_detail_is_public(self):
        url = reverse("blogs:post_detail", args=[self.oldest.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Oldest post")
        self.assertContains(response, "Oldest body.")
        self.assertContains(response, "Written by")
        self.assertContains(response, "alice")

    def test_missing_post_returns_404(self):
        response = self.client.get(
            reverse("blogs:post_detail", args=[999999])
        )
        self.assertEqual(response.status_code, 404)

    def test_anonymous_reader_does_not_see_authoring_links(self):
        response = self.client.get(reverse("blogs:post_detail", args=[self.oldest.pk]))
        self.assertNotContains(response, "Edit this post")
        self.assertNotContains(response, reverse("blogs:post_create"))

    def test_post_title_and_body_are_html_escaped(self):
        post = BlogPost.objects.create(
            title='<script>alert("title")</script>',
            text='<script>alert("body")</script>',
            owner=self.alice,
        )
        listing = self.client.get(reverse("blogs:home"))
        detail = self.client.get(reverse("blogs:post_detail", args=[post.pk]))
        for response in (listing, detail):
            self.assertNotContains(response, "<script>alert")
            self.assertContains(response, "&lt;script&gt;")

    def test_only_the_owner_sees_the_edit_link(self):
        url = reverse("blogs:post_detail", args=[self.oldest.pk])
        edit_url = reverse("blogs:post_edit", args=[self.oldest.pk])

        self.client.force_login(self.alice)
        self.assertContains(self.client.get(url), edit_url)

        self.client.force_login(self.bob)
        self.assertNotContains(self.client.get(url), edit_url)


class EmptyFeedTests(TestCase):
    def test_empty_home_has_a_helpful_call_to_action(self):
        response = self.client.get(reverse("blogs:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "The first page is still blank.")
        self.assertContains(response, reverse("login"))


@override_settings(PASSWORD_HASHERS=FAST_PASSWORD_HASHERS)
class AuthoringProtectionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alice = User.objects.create_user("alice", password=PASSWORD)
        cls.bob = User.objects.create_user("bob", password=PASSWORD)
        cls.admin = User.objects.create_superuser(
            "admin", "admin@example.com", PASSWORD
        )
        cls.alice_post = BlogPost.objects.create(
            title="Alice's post",
            text="Alice owns this text.",
            owner=cls.alice,
        )

    def test_creating_a_post_requires_login_for_get_and_post(self):
        url = reverse("blogs:post_create")
        before = BlogPost.objects.count()

        get_response = self.client.get(url)
        _assert_login_redirect(self, get_response, url)

        post_response = self.client.post(url, {"title": "Sneaky", "text": "Nope"})
        _assert_login_redirect(self, post_response, url)
        self.assertEqual(BlogPost.objects.count(), before)

    def test_creating_a_post_assigns_the_signed_in_user(self):
        self.client.force_login(self.alice)
        url = reverse("blogs:post_create")
        response = self.client.post(
            url,
            {
                "title": "  A new post  ",
                "text": "  Fresh text.  ",
                "owner": self.bob.pk,
            },
        )
        new_post = BlogPost.objects.get(title="A new post")
        self.assertRedirects(response, new_post.get_absolute_url())
        self.assertEqual(new_post.owner, self.alice)
        self.assertEqual(new_post.text, "Fresh text.")
        self.assertIsNotNone(new_post.date_added)

    def test_creating_a_post_rejects_invalid_data(self):
        self.client.force_login(self.alice)
        url = reverse("blogs:post_create")
        before = BlogPost.objects.count()
        response = self.client.post(url, {"title": "   ", "text": "   "})
        self.assertEqual(response.status_code, 200)
        self.assertIn("title", response.context["form"].errors)
        self.assertIn("text", response.context["form"].errors)
        self.assertEqual(BlogPost.objects.count(), before)

    def test_editing_requires_login_for_get_and_post(self):
        url = reverse("blogs:post_edit", args=[self.alice_post.pk])
        get_response = self.client.get(url)
        _assert_login_redirect(self, get_response, url)

        post_response = self.client.post(
            url, {"title": "Changed", "text": "Changed text."}
        )
        _assert_login_redirect(self, post_response, url)
        self.alice_post.refresh_from_db()
        self.assertEqual(self.alice_post.title, "Alice's post")

    def test_owner_can_edit_own_post(self):
        self.client.force_login(self.alice)
        url = reverse("blogs:post_edit", args=[self.alice_post.pk])
        get_response = self.client.get(url)
        self.assertEqual(get_response.status_code, 200)
        self.assertEqual(get_response.context["form"].instance, self.alice_post)

        response = self.client.post(
            url,
            {
                "title": "Alice's revised post",
                "text": "Alice revised this text.",
                "owner": self.bob.pk,  # ignored: owner is not a form field
            },
        )
        self.alice_post.refresh_from_db()
        self.assertRedirects(response, self.alice_post.get_absolute_url())
        self.assertEqual(self.alice_post.title, "Alice's revised post")
        self.assertEqual(self.alice_post.text, "Alice revised this text.")
        self.assertEqual(self.alice_post.owner, self.alice)

    def test_owner_submitting_invalid_edit_sees_errors_and_changes_nothing(self):
        self.client.force_login(self.alice)
        url = reverse("blogs:post_edit", args=[self.alice_post.pk])
        response = self.client.post(url, {"title": "", "text": ""})
        self.assertEqual(response.status_code, 200)
        self.assertIn("title", response.context["form"].errors)
        self.assertIn("text", response.context["form"].errors)
        self.alice_post.refresh_from_db()
        self.assertEqual(self.alice_post.title, "Alice's post")
        self.assertEqual(self.alice_post.text, "Alice owns this text.")

    def test_non_owner_cannot_open_the_edit_form(self):
        self.client.force_login(self.bob)
        url = reverse("blogs:post_edit", args=[self.alice_post.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)
        self.assertTemplateUsed(response, "403.html")
        self.assertContains(response, "no changes were made", status_code=403)

    def test_non_owner_cannot_submit_an_edit(self):
        self.client.force_login(self.bob)
        url = reverse("blogs:post_edit", args=[self.alice_post.pk])
        response = self.client.post(
            url, {"title": "Bob was here", "text": "Not allowed."}
        )
        self.assertEqual(response.status_code, 403)
        self.alice_post.refresh_from_db()
        self.assertEqual(self.alice_post.title, "Alice's post")
        self.assertEqual(self.alice_post.text, "Alice owns this text.")
        self.assertEqual(self.alice_post.owner, self.alice)

    def test_ownership_is_checked_before_form_validation(self):
        """A non-owner gets 403 even when submitting an invalid form."""
        self.client.force_login(self.bob)
        url = reverse("blogs:post_edit", args=[self.alice_post.pk])
        response = self.client.post(url, {"title": "", "text": ""})
        self.assertEqual(response.status_code, 403)
        self.assertTemplateUsed(response, "403.html")
        self.assertNotIn("form", response.context)
        self.alice_post.refresh_from_db()
        self.assertEqual(self.alice_post.title, "Alice's post")

    def test_superuser_still_uses_the_admin_site_for_other_peoples_posts(self):
        self.client.force_login(self.admin)
        url = reverse("blogs:post_edit", args=[self.alice_post.pk])
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_editing_a_missing_post_returns_404_for_a_member(self):
        self.client.force_login(self.alice)
        response = self.client.get(
            reverse("blogs:post_edit", args=[999999])
        )
        self.assertEqual(response.status_code, 404)


@override_settings(PASSWORD_HASHERS=FAST_PASSWORD_HASHERS)
class SignupAndSessionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alice = User.objects.create_user("alice", password=PASSWORD)

    def test_signup_creates_a_user_signs_them_in_and_allows_writing(self):
        response = self.client.post(
            reverse("signup"),
            {
                "username": "carol",
                "password1": "Moonlit-Garden-42!",
                "password2": "Moonlit-Garden-42!",
            },
        )
        self.assertRedirects(response, reverse("blogs:home"))
        carol = User.objects.get(username="carol")
        self.assertTrue(carol.check_password("Moonlit-Garden-42!"))
        self.assertIn("_auth_user_id", self.client.session)
        create_response = self.client.get(reverse("blogs:post_create"))
        self.assertEqual(create_response.status_code, 200)

    def test_signup_rejects_mismatched_passwords(self):
        response = self.client.post(
            reverse("signup"),
            {
                "username": "carol",
                "password1": "Moonlit-Garden-42!",
                "password2": "Moonlit-Garden-99!",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="carol").exists())

    def test_signup_rejects_an_existing_username(self):
        response = self.client.post(
            reverse("signup"),
            {
                "username": "alice",
                "password1": "Moonlit-Garden-42!",
                "password2": "Moonlit-Garden-42!",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.filter(username="alice").count(), 1)

    def test_signed_in_user_is_redirected_away_from_signup(self):
        self.client.force_login(self.alice)
        response = self.client.get(reverse("signup"))
        self.assertRedirects(response, reverse("blogs:home"))

    def test_login_honours_the_next_parameter(self):
        target = reverse("blogs:post_create")
        response = self.client.post(
            f"{reverse('login')}?next={target}",
            {"username": "alice", "password": PASSWORD},
        )
        self.assertRedirects(response, target)

    def test_logout_requires_post_and_ends_the_session(self):
        self.client.force_login(self.alice)
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("blogs:home"))
        self.assertNotIn("_auth_user_id", self.client.session)


@override_settings(PASSWORD_HASHERS=FAST_PASSWORD_HASHERS)
class AdminSiteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(
            "admin", "admin@example.com", PASSWORD
        )
        cls.alice = User.objects.create_user("alice", password=PASSWORD)
        cls.post = BlogPost.objects.create(
            title="Managed in admin",
            text="Admin should see this.",
            owner=cls.alice,
        )

    def test_regular_user_is_redirected_from_the_admin_changelist(self):
        self.client.force_login(self.alice)
        response = self.client.get(
            reverse("admin:blogs_blogpost_changelist")
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("admin:login"), response["Location"])

    def test_admin_changelist_lists_posts_and_their_owners(self):
        self.client.force_login(self.admin)
        response = self.client.get(
            reverse("admin:blogs_blogpost_changelist")
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Managed in admin")
        self.assertContains(response, "alice")
        self.assertContains(response, "Blog posts")

    def test_admin_add_form_exposes_the_owner_field(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("admin:blogs_blogpost_add"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="owner"')
        self.assertContains(response, "Project3 Blog Administration")


@override_settings(PASSWORD_HASHERS=FAST_PASSWORD_HASHERS)
class SeedDemoCommandTests(TestCase):
    def test_seed_creates_accounts_posts_and_is_idempotent(self):
        output = StringIO()
        call_command("seed_demo", stdout=output)

        self.assertEqual(User.objects.count(), 3)
        self.assertEqual(BlogPost.objects.count(), 4)
        admin = User.objects.get(username="admin")
        self.assertTrue(admin.is_superuser)
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.check_password("BlogAdmin!2026"))
        self.assertEqual(BlogPost.objects.filter(owner=admin).count(), 2)

        ordered_titles = list(
            BlogPost.objects.order_by("-date_added").values_list(
                "title", flat=True
            )
        )
        self.assertEqual(
            ordered_titles,
            [
                "A note on public reading",
                "Small habits for clearer writing",
                "Why a blog still matters",
                "Welcome to Project3",
            ],
        )
        self.assertIn("Posts created: 4", output.getvalue())

        second_output = StringIO()
        call_command("seed_demo", stdout=second_output)
        self.assertEqual(User.objects.count(), 3)
        self.assertEqual(BlogPost.objects.count(), 4)
        self.assertIn("Users created: 0", second_output.getvalue())
        self.assertIn("Posts created: 0", second_output.getvalue())

    def test_seeded_member_can_log_in(self):
        call_command("seed_demo", stdout=StringIO())
        self.assertTrue(
            self.client.login(username="alice", password="BlogUser!2026")
        )

    def test_existing_accounts_are_not_modified(self):
        existing = User.objects.create_user("alice", password="Existing-Secret-99!")
        call_command("seed_demo", stdout=StringIO())
        existing.refresh_from_db()
        self.assertTrue(existing.check_password("Existing-Secret-99!"))
        self.assertEqual(User.objects.filter(username="alice").count(), 1)
