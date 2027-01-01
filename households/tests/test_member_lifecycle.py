from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase

from households.models import Household, HouseholdMember, HouseholdRole
from households.services.members import (
    deactivate_household_member,
    link_household_member,
    reactivate_household_member,
    transfer_household_ownership,
)
from households.services.permissions import get_active_membership

User = get_user_model()


class MemberLifecycleTests(TestCase):
    @staticmethod
    def create_user(label):
        return User.objects.create_user(
            **{User.USERNAME_FIELD: f"{label}@example.com"}, password="test-password-123"
        )

    @classmethod
    def setUpTestData(cls):
        cls.home = Household.objects.create(name="Maison")

        def profile(label, role):
            return HouseholdMember.objects.create(
                household=cls.home, display_name=label, role=role, user=cls.create_user(label)
            )

        cls.owner = profile("owner", HouseholdRole.OWNER)
        cls.admin = profile("admin", HouseholdRole.ADMIN)
        cls.other_admin = profile("other", HouseholdRole.ADMIN)
        cls.member = profile("member", HouseholdRole.MEMBER)
        cls.viewer = profile("viewer", HouseholdRole.VIEWER)
        cls.child = HouseholdMember.objects.create(household=cls.home, display_name="Adam")
        cls.candidate = cls.create_user("candidate")

    def rejected(self, operation, actor, member, error=PermissionDenied, **kwargs):
        rows = HouseholdMember.objects.order_by("pk").values()
        before = list(rows)
        with self.assertRaises(error):
            operation(actor=actor, member=member, **kwargs)
        self.assertEqual(list(rows.all()), before)

    def test_managers_can_toggle_ordinary_profiles(self):
        for manager in (self.owner, self.admin):
            for target in (self.member, self.viewer, self.child):
                with self.subTest(manager=manager.pk, member=target.pk):
                    for operation, active in (
                        (deactivate_household_member, False),
                        (reactivate_household_member, True),
                    ):
                        result = operation(actor=manager.user, member=target)
                        target.refresh_from_db()
                        self.assertEqual(result.pk, target.pk)
                        self.assertEqual(target.is_active, active)

    def test_owner_can_toggle_admin(self):
        deactivate_household_member(actor=self.owner.user, member=self.admin)
        self.admin.refresh_from_db()
        self.assertFalse(self.admin.is_active)
        reactivate_household_member(actor=self.owner.user, member=self.admin)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)
        self.assertEqual(self.admin.role, HouseholdRole.ADMIN)

    def test_admin_cannot_toggle_peer_or_owner(self):
        for operation in (deactivate_household_member, reactivate_household_member):
            for target in (self.owner, self.other_admin):
                self.rejected(operation, self.admin.user, target)

    def test_managers_cannot_toggle_themselves(self):
        for operation in (deactivate_household_member, reactivate_household_member):
            for manager in (self.owner, self.admin):
                self.rejected(operation, manager.user, manager)

    def test_repeated_status_changes_do_not_save(self):
        for operation in (deactivate_household_member, reactivate_household_member):
            operation(actor=self.admin.user, member=self.child)
            with patch.object(HouseholdMember, "save") as save:
                operation(actor=self.admin.user, member=self.child)
                save.assert_not_called()

    def test_deactivation_preserves_account_and_profile(self):
        user = self.member.user
        before = self.member.public_id
        deactivate_household_member(actor=self.admin.user, member=self.member)
        user.refresh_from_db()
        self.member.refresh_from_db()
        self.assertTrue(user.is_active)
        self.assertEqual(self.member.user_id, user.pk)
        self.assertEqual(self.member.public_id, before)
        with self.assertRaises(PermissionDenied):
            get_active_membership(actor=user)
        reactivate_household_member(actor=self.admin.user, member=self.member)
        self.assertEqual(get_active_membership(actor=user).pk, self.member.pk)

    def test_reactivation_does_not_enable_disabled_login(self):
        deactivate_household_member(actor=self.admin.user, member=self.member)
        user = self.member.user
        User.objects.filter(pk=user.pk).update(is_active=False)
        reactivate_household_member(actor=self.admin.user, member=self.member)
        user.refresh_from_db()
        self.assertFalse(user.is_active)
        with self.assertRaises(PermissionDenied):
            get_active_membership(actor=user)

    def test_target_role_is_reloaded(self):
        HouseholdMember.objects.filter(pk=self.member.pk).update(role=HouseholdRole.ADMIN)
        self.rejected(deactivate_household_member, self.admin.user, self.member)

    def test_unprivileged_actors_cannot_manage_profiles(self):
        for actor in (self.member.user, self.viewer.user, AnonymousUser(), self.candidate):
            self.rejected(deactivate_household_member, actor, self.child)
            self.rejected(reactivate_household_member, actor, self.child)
            self.rejected(link_household_member, actor, self.child, user=self.candidate)
            self.rejected(transfer_household_ownership, actor, self.admin)

    def test_disabled_manager_cannot_act(self):
        deactivate_household_member(actor=self.owner.user, member=self.admin)
        self.rejected(deactivate_household_member, self.admin.user, self.child)
        self.rejected(link_household_member, self.admin.user, self.child, user=self.candidate)

    def test_inactive_household_blocks_all_operations(self):
        Household.objects.filter(pk=self.home.pk).update(is_active=False)
        actor = self.owner.user
        self.rejected(deactivate_household_member, actor, self.member)
        self.rejected(reactivate_household_member, actor, self.member)
        self.rejected(transfer_household_ownership, actor, self.member)
        self.rejected(link_household_member, actor, self.child, user=self.candidate)

    def test_transfer_preserves_both_profiles_and_leaves_one_owner(self):
        result = transfer_household_ownership(actor=self.owner.user, member=self.member)
        self.assertEqual(result.pk, self.member.pk)
        self.assertEqual(result.role, HouseholdRole.OWNER)
        self.assertEqual(get_active_membership(actor=self.owner.user).role, HouseholdRole.ADMIN)
        owners = self.home.members.filter(role=HouseholdRole.OWNER)
        self.assertEqual(owners.get().user_id, self.member.user_id)
        self.rejected(transfer_household_ownership, self.owner.user, self.admin)

    def test_transfer_to_admin(self):
        transfer_household_ownership(actor=self.owner.user, member=self.admin)
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.role, HouseholdRole.OWNER)

    def test_owner_can_explicitly_choose_viewer(self):
        transfer_household_ownership(actor=self.owner.user, member=self.viewer)
        self.viewer.refresh_from_db()
        self.assertEqual(self.viewer.role, HouseholdRole.OWNER)

    def test_admin_cannot_transfer_ownership(self):
        self.rejected(transfer_household_ownership, self.admin.user, self.member)

    def test_owner_cannot_transfer_to_self(self):
        self.rejected(transfer_household_ownership, self.owner.user, self.owner)

    def test_transfer_requires_linked_account(self):
        self.rejected(transfer_household_ownership, self.owner.user, self.child, ValidationError)

    def test_transfer_requires_active_account(self):
        User.objects.filter(pk=self.member.user_id).update(is_active=False)
        self.rejected(transfer_household_ownership, self.owner.user, self.member, ValidationError)

    def test_transfer_requires_active_membership(self):
        deactivate_household_member(actor=self.owner.user, member=self.member)
        self.rejected(
            transfer_household_ownership, self.owner.user, self.member, HouseholdMember.DoesNotExist
        )

    def test_failed_promotion_rolls_back_demotion(self):
        original_save = HouseholdMember.save

        def fail_on_promotion(instance, *args, **kwargs):
            if instance.role == HouseholdRole.OWNER:
                self.assertEqual(
                    HouseholdMember.objects.get(pk=self.owner.pk).role, HouseholdRole.ADMIN
                )
                raise RuntimeError("Échec simulé pendant la promotion")
            return original_save(instance, *args, **kwargs)

        with patch.object(HouseholdMember, "save", fail_on_promotion):
            self.rejected(transfer_household_ownership, self.owner.user, self.admin, RuntimeError)
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.role, HouseholdRole.OWNER)

    def test_owner_links_existing_profile(self):
        before = self.child.public_id
        result = link_household_member(
            actor=self.owner.user, member=self.child, user=self.candidate
        )
        self.child.refresh_from_db()
        self.assertEqual(result.pk, self.child.pk)
        self.assertEqual(self.child.public_id, before)
        self.assertEqual(self.child.display_name, "Adam")
        self.assertEqual(get_active_membership(actor=self.candidate).pk, self.child.pk)

    def test_admin_can_link_viewer_without_promoting(self):
        HouseholdMember.objects.filter(pk=self.child.pk).update(role=HouseholdRole.VIEWER)
        link_household_member(actor=self.admin.user, member=self.child, user=self.candidate)
        self.child.refresh_from_db()
        self.assertEqual(self.child.role, HouseholdRole.VIEWER)
        self.assertEqual(self.child.user_id, self.candidate.pk)

    def test_existing_link_cannot_be_replaced(self):
        self.rejected(
            link_household_member,
            self.owner.user,
            self.member,
            ValidationError,
            user=self.candidate,
        )

    def test_privileged_account_cannot_be_replaced(self):
        for target in (self.owner, self.admin):
            self.rejected(link_household_member, self.admin.user, target, user=self.candidate)

    def test_account_cannot_be_shared_even_after_deactivation(self):
        for active in (True, False):
            HouseholdMember.objects.filter(pk=self.member.pk).update(is_active=active)
            self.rejected(
                link_household_member,
                self.owner.user,
                self.child,
                ValidationError,
                user=self.member.user,
            )

    def test_inactive_profile_cannot_be_linked(self):
        deactivate_household_member(actor=self.owner.user, member=self.child)
        self.rejected(
            link_household_member,
            self.owner.user,
            self.child,
            HouseholdMember.DoesNotExist,
            user=self.candidate,
        )

    def test_disabled_account_cannot_be_linked_using_stale_object(self):
        User.objects.filter(pk=self.candidate.pk).update(is_active=False)
        self.rejected(
            link_household_member, self.owner.user, self.child, ValidationError, user=self.candidate
        )

    def test_missing_or_unsaved_account_is_rejected(self):
        for candidate in (None, User(), User(pk=self.candidate.pk)):
            self.rejected(
                link_household_member, self.owner.user, self.child, ValidationError, user=candidate
            )

    def test_matching_name_does_not_allow_self_claim(self):
        HouseholdMember.objects.filter(pk=self.child.pk).update(
            display_name=self.candidate.get_username()
        )
        self.rejected(link_household_member, self.candidate, self.child, user=self.candidate)
