from django.contrib.auth import get_user_model
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase
from django.utils import timezone

from .models import BlogPost


class BlogPostOwnerMigrationTests(TransactionTestCase):
    """Verify the 19-5 data migration on a database that already has posts."""

    migrate_from = [("blogs", "0001_initial")]
    migrate_to = [("blogs", "0002_blogpost_owner")]

    def _migrate(self, targets):
        MigrationExecutor(connection).migrate(targets)

    def _build_legacy_database(self, with_existing_user):
        self._migrate(self.migrate_from)

        if with_existing_user:
            get_user_model().objects.create(
                username="legacy_member", password="!"
            )

        # The 0001 table has no owner column, so insert through raw SQL rather
        # than through the final model class.
        with connection.cursor() as cursor:
            cursor.execute(
                "INSERT INTO blogs_blogpost (title, text, date_added) "
                "VALUES (%s, %s, %s)",
                [
                    "A post from before 19-5",
                    "This row has no owner yet.",
                    timezone.now(),
                ],
            )
            return cursor.lastrowid

    def _migrate_forward(self):
        self._migrate(self.migrate_to)

    def tearDown(self):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(executor.loader.graph.leaf_nodes())
        super().tearDown()

    def test_existing_post_gets_an_existing_user_as_owner(self):
        post_pk = self._build_legacy_database(with_existing_user=True)
        self._migrate_forward()

        post = BlogPost.objects.get(pk=post_pk)
        self.assertEqual(post.owner.username, "legacy_member")

    def test_placeholder_author_is_created_when_no_user_exists(self):
        post_pk = self._build_legacy_database(with_existing_user=False)
        self._migrate_forward()

        post = BlogPost.objects.select_related("owner").get(pk=post_pk)
        self.assertEqual(post.owner.username, "legacy_author")
        self.assertEqual(post.owner.password, "!")
        self.assertTrue(post.owner.is_active)
