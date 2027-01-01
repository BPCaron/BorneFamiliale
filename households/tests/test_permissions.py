from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied
from django.test import TestCase

from households.models import Household, HouseholdMember, HouseholdRole
from households.services.permissions import get_active_membership, require_household_role

User = get_user_model()


class HouseholdPermissionTests(TestCase):
    """Vérifie l'accès au foyer et les rôles indépendamment des vues HTTP."""

    @classmethod
    def setUpTestData(cls):
        cls.home = Household.objects.create(name="Maison")
        cls.users = {}
        cls.memberships = {}

        for role in HouseholdRole:
            user = User.objects.create_user(
                **{User.USERNAME_FIELD: f"{role.value}@example.com"},
                password="test-password-123",
            )
            cls.users[role] = user
            cls.memberships[role] = HouseholdMember.objects.create(
                household=cls.home,
                user=user,
                display_name=role.label,
                role=role,
            )

        cls.outsider = User.objects.create_user(
            **{User.USERNAME_FIELD: "outside@example.com"},
            password="test-password-123",
        )

    def test_returns_active_membership_for_each_role(self):
        for role, user in self.users.items():
            with self.subTest(role=role):
                result = get_active_membership(actor=user)
                self.assertEqual(result, self.memberships[role])

    def test_profile_without_account_cannot_be_claimed_by_matching_name(self):
        HouseholdMember.objects.create(
            household=self.home,
            display_name="outside@example.com",
        )
        with self.assertRaises(PermissionDenied):
            get_active_membership(actor=self.outsider)

    def test_anonymous_user_cannot_use_profile_without_account(self):
        with self.assertRaises(PermissionDenied):
            get_active_membership(actor=AnonymousUser())

    def test_unsaved_user_cannot_use_profile_without_account(self):
        actor = User(**{User.USERNAME_FIELD: "unsaved@example.com"})
        with self.assertRaises(PermissionDenied):
            get_active_membership(actor=actor)

    def test_inactive_user_is_denied_even_as_owner(self):
        actor = self.users[HouseholdRole.OWNER]
        actor.is_active = False
        actor.save(update_fields=["is_active"])

        with self.assertRaises(PermissionDenied):
            get_active_membership(actor=actor)

    def test_inactive_membership_is_denied(self):
        membership = self.memberships[HouseholdRole.ADMIN]
        membership.is_active = False
        membership.save(update_fields=["is_active"])

        with self.assertRaises(PermissionDenied):
            get_active_membership(actor=membership.user)

    def test_inactive_household_is_denied_even_as_owner(self):
        Household.objects.filter(pk=self.home.pk).update(is_active=False)

        with self.assertRaises(PermissionDenied):
            get_active_membership(actor=self.users[HouseholdRole.OWNER])

    def test_user_without_membership_is_denied(self):
        with self.assertRaises(PermissionDenied):
            get_active_membership(actor=self.outsider)

    def test_management_roles_allow_owner_and_admin_only(self):
        allowed = {HouseholdRole.OWNER, HouseholdRole.ADMIN}
        for role, user in self.users.items():
            with self.subTest(role=role):
                if role in allowed:
                    membership = require_household_role(actor=user, allowed_roles=allowed)
                    self.assertEqual(membership, self.memberships[role])
                else:
                    with self.assertRaises(PermissionDenied):
                        require_household_role(actor=user, allowed_roles=allowed)

    def test_admin_cannot_perform_owner_only_action(self):
        with self.assertRaises(PermissionDenied):
            require_household_role(
                actor=self.users[HouseholdRole.ADMIN],
                allowed_roles={HouseholdRole.OWNER},
            )

    def test_staff_without_membership_is_denied(self):
        self.outsider.is_staff = True
        self.outsider.save(update_fields=["is_staff"])
        with self.assertRaises(PermissionDenied):
            require_household_role(actor=self.outsider, allowed_roles=set(HouseholdRole))

    def test_empty_allowed_roles_denies_even_owner(self):
        with self.assertRaises(PermissionDenied):
            require_household_role(actor=self.users[HouseholdRole.OWNER], allowed_roles=set())

    def test_django_staff_and_superuser_cannot_bypass_household_role(self):
        actor = self.users[HouseholdRole.VIEWER]
        for superuser in (False, True):
            with self.subTest(is_superuser=superuser):
                actor.is_staff = True
                actor.is_superuser = superuser
                actor.save(update_fields=["is_staff", "is_superuser"])

                with self.assertRaises(PermissionDenied):
                    require_household_role(
                        actor=actor,
                        allowed_roles={HouseholdRole.OWNER, HouseholdRole.ADMIN},
                    )

    def test_access_is_revoked_immediately_after_membership_deactivation(self):
        actor = self.users[HouseholdRole.ADMIN]
        allowed = {HouseholdRole.ADMIN}
        result = require_household_role(actor=actor, allowed_roles=allowed)
        self.assertEqual(result, self.memberships[HouseholdRole.ADMIN])
        HouseholdMember.objects.filter(pk=result.pk).update(is_active=False)
        with self.assertRaises(PermissionDenied):
            require_household_role(actor=actor, allowed_roles=allowed)
        self.assertEqual(
            get_active_membership(actor=self.users[HouseholdRole.OWNER]),
            self.memberships[HouseholdRole.OWNER],
        )
