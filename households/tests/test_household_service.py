from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import ValidationError
from django.test import TestCase

from households.models import Household, HouseholdMember, HouseholdRole
from households.services.households import (
    create_household,
    get_household,
)

User = get_user_model()


class CreateHouseholdTests(TestCase):
    """Vérifie la création conjointe du foyer et de son propriétaire."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            **{User.USERNAME_FIELD: "bruno@example.com"},
            password="test-password-123",
        )

    def create(self, **overrides):
        data = {
            "user": self.user,
            "name": "Famille Caron",
            "display_name": "Bruno",
        }
        return create_household(**{**data, **overrides})

    def assert_no_household_or_member(self):
        self.assertFalse(Household.objects.exists())
        self.assertFalse(HouseholdMember.objects.exists())

    def test_returns_persisted_household_with_default_timezone(self):
        household = self.create()

        self.assertIsInstance(household, Household)
        self.assertEqual(Household.objects.get(), household)
        household.refresh_from_db()
        self.assertEqual(household.name, "Famille Caron")
        self.assertEqual(household.timezone, settings.TIME_ZONE)
        self.assertTrue(household.is_active)

    def test_creates_exactly_one_active_owner(self):
        household = self.create()

        owner = household.members.get()
        self.assertEqual(owner.user, self.user)
        self.assertEqual(owner.role, HouseholdRole.OWNER)
        self.assertEqual(owner.display_name, "Bruno")
        self.assertTrue(owner.is_active)

    def test_strips_whitespace_from_names_and_timezone(self):
        household = self.create(
            name="  Maison  ",
            display_name="  Bruno  ",
            timezone="  America/Vancouver  ",
        )

        household.refresh_from_db()
        self.assertEqual(household.name, "Maison")
        self.assertEqual(household.members.get().display_name, "Bruno")
        self.assertEqual(household.timezone, "America/Vancouver")

    def test_second_creation_is_rejected(self):
        self.create()
        with self.assertRaises(ValidationError) as context:
            self.create(name="Deuxième foyer")
        self.assertEqual(context.exception.code, "household_exists")

    def test_rejects_anonymous_user(self):
        with self.assertRaises(ValidationError):
            self.create(user=AnonymousUser())

        self.assert_no_household_or_member()

    def test_rejects_inactive_user(self):
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])

        with self.assertRaises(ValidationError):
            self.create()

        self.assert_no_household_or_member()

    def test_rejects_unsaved_user(self):
        user = User(**{User.USERNAME_FIELD: "unsaved@example.com"})

        with self.assertRaises(ValidationError):
            self.create(user=user)

        self.assert_no_household_or_member()

    def test_rejects_blank_household_name(self):
        with self.assertRaises(ValidationError) as context:
            self.create(name="   ")

        self.assertIn("name", context.exception.error_dict)
        self.assert_no_household_or_member()

    def test_rejects_invalid_timezone(self):
        with self.assertRaises(ValidationError) as context:
            self.create(timezone="Invalid/Timezone")

        self.assertEqual(context.exception.error_dict["timezone"][0].code, "invalid_timezone")
        self.assert_no_household_or_member()

    def test_rolls_back_household_when_owner_name_is_blank(self):
        # Le foyer a déjà été enregistré lorsque la validation du membre échoue.
        with self.assertRaises(ValidationError) as context:
            self.create(display_name="   ")

        self.assertIn("display_name", context.exception.error_dict)
        self.assert_no_household_or_member()

    def test_failed_creation_preserves_existing_household_and_owner(self):
        existing = self.create()
        owner = existing.members.get()

        with self.assertRaises(ValidationError) as context:
            self.create(name="Autre foyer")

        self.assertEqual(context.exception.code, "household_exists")
        self.assertEqual(Household.objects.get(), existing)
        self.assertEqual(HouseholdMember.objects.get(), owner)

    def test_too_long_display_name_rolls_back_new_household(self):
        with self.assertRaises(ValidationError) as context:
            self.create(display_name="A" * 101)
        self.assertIn("display_name", context.exception.error_dict)
        self.assert_no_household_or_member()


class GetHouseholdTests(TestCase):
    def test_get_existing_household(self):
        household = Household.objects.create(name="Maison")

        self.assertEqual(get_household(), household)

    def test_get_household_when_not_configured(self):
        with self.assertRaises(Household.DoesNotExist):
            get_household()

    def test_get_inactive_household(self):
        household = Household.objects.create(
            name="Maison",
            is_active=False,
        )

        self.assertEqual(get_household(), household)
