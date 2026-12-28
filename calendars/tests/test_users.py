from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth import authenticate
from django.db import transaction, IntegrityError

User = get_user_model()


class UserTest(TestCase):

    def test_create_user(self):
        user = User.objects.create_user(
            email="test@example.com",
            password="TestPassword123!",
        )

        user.refresh_from_db()

        self.assertIsNotNone(user.pk)
        self.assertEqual(user.email, "test@example.com")
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertEqual(user.check_password("TestPassword123!"), True)
        self.assertNotEqual(
            user.password,
            "TestPassword123!",
        )
        self.assertFalse(
            user.check_password("MauvaisMotDePasse")
        )

    def test_create_user_without_email(self):
        with self.assertRaises(ValueError) as context:
            User.objects.create_user(
                email="",
                password="TestPassword123!",
            )

        self.assertEqual(
            str(context.exception),
            "Une adresse courriel est obligatoire.",
        )

    def test_duplicate_email(self):
        User.objects.create_user(
            email="test@example.com",
            password="TestPassword123!",
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                User.objects.create_user(
                    email="test@example.com",
                    password="TestPassword123!",
                )

        self.assertEqual(
            User.objects.filter(email="test@example.com").count(),
            1,
        )


    def test_create_user_without_password(self):
        user = User.objects.create_user(
            email="test@example.com",
            password=None,
        )

        user.refresh_from_db()

        self.assertIsNotNone(user.pk)
        self.assertFalse(user.has_usable_password())
        self.assertFalse(user.check_password(""))

    def test_create_superuser(self):
        user = User.objects.create_superuser(
            email="admin@example.com",
            password="TestPassword123!",
        )

        user.refresh_from_db()

        self.assertIsNotNone(user.pk)
        self.assertTrue(user.is_active)
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)
        self.assertTrue(user.has_perm("calendars.add_calendar"))
        self.assertTrue(user.has_perm("calendars.change_calendar"))
        self.assertTrue(user.has_perm("calendars.delete_calendar"))
        self.assertTrue(user.has_perm("calendars.view_calendar"))

    def test_superuser_without_staff(self):
        with self.assertRaises(ValueError):
            User.objects.create_superuser(
                email="admin@example.com",
                password="TestPassword123!",
                is_staff=False,
            )

    def test_superuser_without_superuser_flag(self):
        with self.assertRaises(ValueError):
            User.objects.create_superuser(
                email="admin@example.com",
                password="TestPassword123!",
                is_superuser=False,
            )

    def test_authenticate_by_email(self):
        user = User.objects.create_user(
            email="test@example.com",
            password="TestPassword123!",
        )

        authenticated_user = authenticate(
            email="test@example.com",
            password="TestPassword123!",
        )

        self.assertIsNotNone(authenticated_user)
        self.assertEqual(authenticated_user.pk, user.pk)

    def test_authenticate_with_wrong_password(self):
        user = User.objects.create_user(
            email="test@example.com",
            password="TestPassword123!",
        )

        authenticated_user = authenticate(
            email="test@example.com",
            password="TestPassword123",
        )

        self.assertIsNone(authenticated_user)

    def test_authenticate_user_without_password(self):
        User.objects.create_user(
            email="test@example.com",
            password=None,
        )

        authenticated_user = authenticate(
            email="test@example.com",
            password="TestPassword123!",
        )

        self.assertIsNone(authenticated_user)