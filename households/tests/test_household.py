import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from households.models import Household


class HouseholdTests(TestCase):
    def setUp(self):
        self.household = Household.objects.create(name="Famille Caron")

    def test_create_household(self):
        self.assertEqual(self.household.name, "Famille Caron")
        self.assertEqual(self.household.timezone, settings.TIME_ZONE)
        self.assertTrue(self.household.is_active)
        self.assertIsNotNone(self.household.pk)
        self.assertIsNotNone(self.household.created_at)
        self.assertIsNotNone(self.household.updated_at)

    def test_public_id_is_uuid(self):
        self.assertIsInstance(self.household.public_id, uuid.UUID)

    def test_public_id_is_generated_independently(self):
        # L'UUID est généré dès l'instanciation, sans écriture SQL.
        other = Household(name="Autre foyer")
        self.assertNotEqual(self.household.public_id, other.public_id)

    def test_database_rejects_a_second_household(self):
        for name in ("Famille Caron", "Chalet"):
            with self.subTest(name=name):
                with self.assertRaises(IntegrityError), transaction.atomic():
                    Household.objects.create(name=name)
                self.assertEqual(Household.objects.get(), self.household)

    def test_inactive_household_still_counts(self):
        Household.objects.filter(pk=self.household.pk).update(is_active=False)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Household.objects.create(name="Autre foyer")
        self.assertEqual(Household.objects.get(), self.household)

    def test_existing_household_can_be_updated(self):
        self.household.name = "Maison"
        self.household.full_clean()
        self.household.save()
        self.assertEqual(Household.objects.get().name, "Maison")

    def test_valid_timezones(self):
        for timezone in ("America/Toronto", "America/Vancouver", "Europe/Paris", "UTC"):
            with self.subTest(timezone=timezone):
                self.household.timezone = timezone
                self.household.full_clean()

    def test_invalid_timezones(self):
        for timezone in ("America/Victoriaville", "Invalid/Timezone", "Bonjour", "/Europe/Paris"):
            with self.subTest(timezone=timezone):
                self.household.timezone = timezone
                with self.assertRaises(ValidationError) as context:
                    self.household.full_clean()
                self.assertEqual(
                    context.exception.error_dict["timezone"][0].code, "invalid_timezone"
                )

    def test_string_representation(self):
        self.assertEqual(str(self.household), "Famille Caron")

    def test_empty_name_is_invalid(self):
        self.household.name = ""
        with self.assertRaises(ValidationError) as context:
            self.household.full_clean()
        self.assertIn("name", context.exception.error_dict)
