from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase

from households.models import Household, HouseholdMember, HouseholdRole
from households.services.members import add_household_member

User = get_user_model()


class AddHouseholdMemberTests(TestCase):
    """Teste le service d'ajout dans une installation à foyer unique."""

    @staticmethod
    def create_user(label):
        return User.objects.create_user(
            **{User.USERNAME_FIELD: f"{label}@example.com"},
            password="test-password-123",
        )

    @classmethod
    def setUpTestData(cls):
        cls.home = Household.objects.create(name="Maison")
        cls.actors = {}
        for role in HouseholdRole:
            actor = cls.create_user(role.value)
            cls.actors[role] = actor
            HouseholdMember.objects.create(
                household=cls.home, user=actor, display_name=role.label, role=role
            )
        cls.candidate = cls.create_user("candidate")

    def add(self, **overrides):
        data = {"actor": self.actors[HouseholdRole.OWNER], "display_name": "Adam"}
        return add_household_member(**{**data, **overrides})

    def assert_rejected(self, error, **kwargs):
        # Un refus ne doit ni ajouter un profil ni modifier les membres existants.
        members = HouseholdMember.objects.order_by("pk").values()
        before = list(members)
        with self.assertRaises(error) as context:
            self.add(**kwargs)
        self.assertEqual(list(members.all()), before)
        return context.exception

    def test_owner_creates_profile_without_user(self):
        member = self.add()
        member.refresh_from_db()
        self.assertEqual(member.household, self.home)
        self.assertIsNone(member.user_id)
        self.assertEqual(member.display_name, "Adam")
        self.assertEqual(member.role, HouseholdRole.MEMBER)
        self.assertEqual(member.color, "#CBD5E1")
        self.assertTrue(member.is_active)

    def test_multiple_profiles_without_user_are_allowed(self):
        first = self.add(display_name="Adam")
        second = self.add(display_name="Julie")
        self.assertNotEqual(first.pk, second.pk)
        self.assertEqual(self.home.members.filter(user__isnull=True).count(), 2)

    def test_trims_display_name_and_preserves_color(self):
        member = self.add(display_name="  Adam  ", color="#12AbEf")
        member.refresh_from_db()
        self.assertEqual(member.display_name, "Adam")
        self.assertEqual(member.color, "#12AbEf")

    def test_role_matrix(self):
        # Pour chaque paire autorisée, on utilise un compte distinct.
        allowed = {
            HouseholdRole.OWNER: {HouseholdRole.ADMIN, HouseholdRole.MEMBER, HouseholdRole.VIEWER},
            HouseholdRole.ADMIN: {HouseholdRole.MEMBER, HouseholdRole.VIEWER},
            HouseholdRole.MEMBER: set(),
            HouseholdRole.VIEWER: set(),
        }
        for actor_role, actor in self.actors.items():
            for target_role in HouseholdRole:
                with self.subTest(actor=actor_role, target=target_role):
                    user = self.create_user(f"{actor_role.value}-{target_role.value}")
                    if target_role not in allowed[actor_role]:
                        self.assert_rejected(
                            PermissionDenied, actor=actor, role=target_role, user=user
                        )
                        continue
                    member = self.add(actor=actor, role=target_role, user=user)
                    member.refresh_from_db()
                    self.assertEqual(member.role, target_role)
                    self.assertEqual(member.user_id, user.pk)
                    self.assertEqual(member.household_id, self.home.pk)

    def test_admin_can_add_child_without_account(self):
        child = self.add(actor=self.actors[HouseholdRole.ADMIN])
        self.assertIsNone(child.user_id)
        self.assertEqual(child.role, HouseholdRole.MEMBER)

    def test_admin_cannot_grant_admin_using_string_value(self):
        self.assert_rejected(
            PermissionDenied,
            actor=self.actors[HouseholdRole.ADMIN],
            role="admin",
            user=self.candidate,
        )

    def test_anonymous_actor_is_denied(self):
        self.assert_rejected(PermissionDenied, actor=AnonymousUser())

    def test_user_without_membership_is_denied(self):
        self.assert_rejected(PermissionDenied, actor=self.candidate)

    def test_inactive_actor_is_denied(self):
        actor = self.actors[HouseholdRole.OWNER]
        actor.is_active = False
        actor.save(update_fields=["is_active"])
        self.assert_rejected(PermissionDenied, actor=actor)

    def test_inactive_membership_is_denied(self):
        actor = self.actors[HouseholdRole.ADMIN]
        self.home.members.filter(user=actor).update(is_active=False)
        self.assert_rejected(PermissionDenied, actor=actor)

    def test_inactive_household_is_denied(self):
        self.home.is_active = False
        self.home.save(update_fields=["is_active"])
        self.assert_rejected(PermissionDenied)

    def test_duplicate_user_is_rejected(self):
        self.assert_rejected(ValidationError, user=self.actors[HouseholdRole.MEMBER])

    def test_admin_requires_linked_user(self):
        self.assert_rejected(ValidationError, role=HouseholdRole.ADMIN)

    def test_inactive_target_user_is_rejected(self):
        self.candidate.is_active = False
        self.candidate.save(update_fields=["is_active"])
        self.assert_rejected(ValidationError, user=self.candidate)

    def test_unsaved_target_user_is_rejected(self):
        user = User(**{User.USERNAME_FIELD: "unsaved@example.com"})
        self.assert_rejected(ValidationError, user=user)

    def test_invalid_display_name_is_rejected(self):
        for name in ("", "   ", "A" * 101):
            with self.subTest(name=name):
                error = self.assert_rejected(ValidationError, display_name=name)
                self.assertIn("display_name", error.error_dict)

    def test_invalid_color_is_rejected(self):
        error = self.assert_rejected(ValidationError, color="#ZZZZZZ")
        self.assertIn("color", error.error_dict)

    def test_unknown_role_is_rejected(self):
        error = self.assert_rejected(ValidationError, role="superuser")
        self.assertIn("role", error.error_dict)
