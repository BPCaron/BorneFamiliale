from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.utils import timezone

from households.models import Household, HouseholdMember, HouseholdRole
from households.services.members import update_household_member

User = get_user_model()


class UpdateHouseholdMemberTests(TestCase):
    @staticmethod
    def create_user(label):
        return User.objects.create_user(
            **{User.USERNAME_FIELD: f"{label}@example.com"},
            password="test-password-123",
        )

    @classmethod
    def setUpTestData(cls):
        cls.home = Household.objects.create(name="Maison")

        def profile(label, role):
            return HouseholdMember.objects.create(
                household=cls.home, display_name=label, user=cls.create_user(label), role=role
            )

        cls.owner = profile("owner", HouseholdRole.OWNER)
        cls.admin = profile("admin", HouseholdRole.ADMIN)
        cls.other_admin = profile("admin2", HouseholdRole.ADMIN)
        cls.member = profile("member", HouseholdRole.MEMBER)
        cls.viewer = profile("viewer", HouseholdRole.VIEWER)
        cls.child = HouseholdMember.objects.create(household=cls.home, display_name="Adam")

    def assert_rejected(self, actor, target, error=PermissionDenied, **changes):
        # Relire la base après chaque refus, y compris après une validation partielle.
        rows = HouseholdMember.objects.order_by("pk").values()
        before = list(rows)
        with self.assertRaises(error) as caught:
            update_household_member(actor=actor, member=target, **changes)
        self.assertEqual(list(rows.all()), before)
        return caught.exception

    def test_each_role_can_edit_own_profile_and_resubmit_same_role(self):
        for target in (self.owner, self.admin, self.member, self.viewer):
            with self.subTest(role=target.role):
                original_role = target.role
                result = update_household_member(
                    actor=target.user,
                    member=target,
                    display_name="  Alex  ",
                    color="#12AbEf",
                    role=original_role,
                )
                target.refresh_from_db()
                self.assertEqual(result.pk, target.pk)
                self.assertEqual(result.display_name, "Alex")
                self.assertEqual(target.display_name, "Alex")
                self.assertEqual(target.color, "#12AbEf")
                self.assertEqual(target.role, original_role)

    def test_no_one_can_change_own_role(self):
        for target in (self.owner, self.admin, self.member, self.viewer):
            for role in HouseholdRole:
                if role != target.role:
                    with self.subTest(current=target.role, requested=role):
                        self.assert_rejected(target.user, target, display_name="Alex", role=role)

    def test_owner_can_promote_member(self):
        update_household_member(actor=self.owner.user, member=self.member, role=HouseholdRole.ADMIN)
        self.member.refresh_from_db()
        self.assertEqual(self.member.role, HouseholdRole.ADMIN)

    def test_owner_can_edit_and_demote_admin(self):
        update_household_member(
            actor=self.owner.user, member=self.admin, display_name="Alex", role=HouseholdRole.MEMBER
        )
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.role, HouseholdRole.MEMBER)
        self.assertEqual(self.admin.display_name, "Alex")

    def test_ownership_requires_separate_transfer(self):
        self.assert_rejected(self.owner.user, self.admin, role=HouseholdRole.OWNER)

    def test_admin_can_switch_between_member_and_viewer(self):
        for target, role in (
            (self.member, HouseholdRole.VIEWER),
            (self.viewer, HouseholdRole.MEMBER),
        ):
            with self.subTest(role=role):
                update_household_member(actor=self.admin.user, member=target, role=role)
                target.refresh_from_db()
                self.assertEqual(target.role, role)

    def test_admin_can_edit_profile_without_user(self):
        update_household_member(actor=self.admin.user, member=self.child, display_name="Lou")
        self.child.refresh_from_db()
        self.assertEqual(self.child.display_name, "Lou")
        self.assertIsNone(self.child.user_id)

    def test_admin_cannot_edit_owner_or_another_admin(self):
        for target in (self.owner, self.other_admin):
            with self.subTest(role=target.role):
                self.assert_rejected(self.admin.user, target, color="#112233")

    def test_admin_cannot_grant_privileged_roles(self):
        for role in (HouseholdRole.ADMIN, HouseholdRole.OWNER):
            with self.subTest(role=role):
                self.assert_rejected(self.admin.user, self.member, role=role)

    def test_member_and_viewer_cannot_edit_someone_else(self):
        for actor in (self.member.user, self.viewer.user):
            with self.subTest(actor=actor.pk):
                self.assert_rejected(actor, self.child, display_name="Lou")

    def test_staff_without_membership_has_no_access(self):
        outsider = self.create_user("outside")
        outsider.is_staff = True
        outsider.is_superuser = True
        outsider.save()
        self.assert_rejected(outsider, self.member, color="#123456")

    def test_anonymous_actor_is_denied(self):
        self.assert_rejected(AnonymousUser(), self.member, display_name="Alex")

    def test_inactive_user_is_denied(self):
        actor = self.admin.user
        actor.is_active = False
        actor.save()
        self.assert_rejected(actor, self.member, display_name="Alex")

    def test_inactive_membership_is_denied(self):
        HouseholdMember.objects.filter(pk=self.admin.pk).update(is_active=False)
        self.assert_rejected(self.admin.user, self.member, display_name="Alex")

    def test_inactive_household_is_denied(self):
        Household.objects.filter(pk=self.home.pk).update(is_active=False)
        self.assert_rejected(self.owner.user, self.member, display_name="Alex")

    def test_inactive_target_is_excluded(self):
        HouseholdMember.objects.filter(pk=self.member.pk).update(is_active=False)
        self.assert_rejected(
            self.owner.user, self.member, HouseholdMember.DoesNotExist, color="#123456"
        )

    def test_deleted_target_is_excluded(self):
        HouseholdMember.objects.filter(pk=self.member.pk).delete()
        self.assert_rejected(
            self.owner.user, self.member, HouseholdMember.DoesNotExist, display_name="Alex"
        )

    def test_stale_target_cannot_bypass_admin_protection(self):
        HouseholdMember.objects.filter(pk=self.member.pk).update(role=HouseholdRole.ADMIN)
        self.assert_rejected(self.admin.user, self.member, display_name="Alex")

    def test_demoted_actor_loses_privileges_immediately(self):
        HouseholdMember.objects.filter(pk=self.admin.pk).update(role=HouseholdRole.MEMBER)
        self.assert_rejected(self.admin.user, self.member, display_name="Alex")

    def test_profile_without_user_cannot_be_promoted_to_admin(self):
        self.assert_rejected(self.owner.user, self.child, ValidationError, role=HouseholdRole.ADMIN)

    def test_invalid_fields_do_not_persist_other_changes(self):
        for field, value in (
            ("display_name", "   "),
            ("display_name", "a" * 101),
            ("role", "unknown"),
            ("role", ""),
            ("color", "#XYZ123"),
            ("color", ""),
        ):
            with self.subTest(field=field, value=value):
                changes = {"display_name": "Alex", "color": "#123456", field: value}
                error = self.assert_rejected(
                    self.owner.user, self.member, ValidationError, **changes
                )
                self.assertIn(field, error.message_dict)

    def test_partial_update_preserves_recent_changes_and_updates_timestamp(self):
        yesterday = timezone.now() - timedelta(days=1)
        HouseholdMember.objects.filter(pk=self.member.pk).update(
            display_name="Récent", updated_at=yesterday
        )
        result = update_household_member(actor=self.owner.user, member=self.member, color="#ABCDEF")
        self.assertEqual(result.display_name, "Récent")
        self.member.refresh_from_db()
        self.assertEqual(self.member.display_name, "Récent")
        self.assertEqual(self.member.color, "#ABCDEF")
        self.assertGreater(self.member.updated_at, yesterday)

    def test_no_changes_skip_save(self):
        before = self.member.updated_at
        result = update_household_member(actor=self.owner.user, member=self.member)
        self.member.refresh_from_db()
        self.assertEqual(result.pk, self.member.pk)
        self.assertEqual(self.member.updated_at, before)

    def test_protected_fields_are_not_service_arguments(self):
        for field, value in (
            ("user", self.viewer.user),
            ("household", self.home),
            ("is_active", False),
        ):
            with self.subTest(field=field):
                self.assert_rejected(self.owner.user, self.member, TypeError, **{field: value})
