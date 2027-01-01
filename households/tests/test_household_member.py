import uuid

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase

from households.models import Household, HouseholdMember, HouseholdRole

User = get_user_model()


class HouseholdMemberTests(TestCase):
    """Vérifie les profils familiaux, les contraintes SQL et les suppressions."""

    @classmethod
    def setUpTestData(cls):
        cls.household = Household.objects.create(name="Maison")
        cls.user = User.objects.create_user(
            **{User.USERNAME_FIELD: "bruno@example.com"},
            password="test-password-123",
        )
        cls.other_user = User.objects.create_user(
            **{User.USERNAME_FIELD: "alex@example.com"},
            password="test-password-456",
        )

    def create_member(self, **overrides):
        data = {
            "household": self.household,
            "display_name": "Adam",
        }
        return HouseholdMember.objects.create(**{**data, **overrides})

    def test_member_without_user_has_expected_defaults(self):
        member = self.create_member()
        member.full_clean()

        self.assertIsNone(member.user_id)
        self.assertEqual(member.role, HouseholdRole.MEMBER)
        self.assertEqual(member.color, "#CBD5E1")
        self.assertTrue(member.is_active)
        self.assertIsInstance(member.public_id, uuid.UUID)
        self.assertIsNotNone(member.created_at)
        self.assertIsNotNone(member.updated_at)

    def test_string_representation(self):
        member = self.create_member()
        self.assertEqual(str(member), "Adam - Maison")

    def test_multiple_profiles_without_user_are_allowed(self):
        first = self.create_member()
        second = self.create_member(display_name="Julie", role=HouseholdRole.VIEWER)

        self.assertNotEqual(first.public_id, second.public_id)
        self.assertEqual(self.household.members.filter(user__isnull=True).count(), 2)

    def test_membership_can_be_found_from_user_and_household(self):
        member = self.create_member(user=self.user, role=HouseholdRole.ADMIN)
        self.assertEqual(self.household.members.get(), member)
        self.assertEqual(self.user.household_memberships.get(), member)

    def test_duplicate_user_in_same_household_is_rejected(self):
        original = self.create_member(user=self.user)

        # Le savepoint permet de réinterroger la base après l'erreur attendue.
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.create_member(user=self.user, display_name="Autre profil")

        self.assertEqual(self.household.members.get(), original)

    def test_second_owner_in_same_household_is_rejected(self):
        owner = self.create_member(user=self.user, role=HouseholdRole.OWNER)

        with self.assertRaises(IntegrityError), transaction.atomic():
            self.create_member(user=self.other_user, role=HouseholdRole.OWNER)

        self.assertEqual(self.household.members.get(), owner)

    def test_cannot_promote_admin_to_second_owner(self):
        self.create_member(user=self.user, role=HouseholdRole.OWNER)
        admin = self.create_member(user=self.other_user, role=HouseholdRole.ADMIN)
        with self.assertRaises(IntegrityError), transaction.atomic():
            HouseholdMember.objects.filter(pk=admin.pk).update(role=HouseholdRole.OWNER)
        admin.refresh_from_db()
        self.assertEqual(admin.role, HouseholdRole.ADMIN)

    def test_privileged_roles_require_a_user(self):
        for role in (HouseholdRole.OWNER, HouseholdRole.ADMIN):
            with self.subTest(role=role):
                with self.assertRaises(IntegrityError), transaction.atomic():
                    self.create_member(role=role)

    def test_inactive_owner_is_rejected_on_creation(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.create_member(user=self.user, role=HouseholdRole.OWNER, is_active=False)

    def test_owner_cannot_be_deactivated_by_direct_update(self):
        owner = self.create_member(user=self.user, role=HouseholdRole.OWNER)

        with self.assertRaises(IntegrityError), transaction.atomic():
            HouseholdMember.objects.filter(pk=owner.pk).update(is_active=False)

        owner.refresh_from_db()
        self.assertTrue(owner.is_active)

    def test_regular_member_can_be_deactivated(self):
        member = self.create_member()
        member.is_active = False
        member.save(update_fields=["is_active"])
        member.refresh_from_db()
        self.assertFalse(member.is_active)

    def test_invalid_role_is_rejected_by_database(self):
        # objects.create() ne lance pas full_clean() : on teste bien la contrainte SQL.
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.create_member(user=self.user, role="superuser")

    def test_valid_colors(self):
        member = self.create_member()
        for color in ("#000000", "#FFFFFF", "#aB12cD"):
            with self.subTest(color=color):
                member.color = color
                member.full_clean()

    def test_invalid_colors(self):
        member = self.create_member()
        for color in ("#FFF", "123456", "#GG0000", "#1234567"):
            with self.subTest(color=color):
                member.color = color
                with self.assertRaises(ValidationError) as context:
                    member.full_clean()
                self.assertIn("color", context.exception.error_dict)

    def test_deleting_household_removes_members_but_preserves_users(self):
        owner = self.create_member(user=self.user, role=HouseholdRole.OWNER)
        child = self.create_member()

        self.household.delete()

        self.assertFalse(HouseholdMember.objects.filter(pk__in=[owner.pk, child.pk]).exists())
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

    def test_linked_user_is_protected_from_deletion(self):
        member = self.create_member(user=self.user)

        with self.assertRaises(ProtectedError):
            self.user.delete()

        member.refresh_from_db()
        self.assertEqual(member.user_id, self.user.pk)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())
