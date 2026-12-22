from rest_framework.exceptions import NotFound
from rest_framework.permissions import BasePermission

from organizations.models import Membership, MembershipRole


class IsOrganizationMember(BasePermission):
    """The user must be a member of the organization in the URL (organization_id)."""

    allowed_roles = None  # None = any role
    message = "Your role in this organization does not allow this action."

    def has_permission(self, request, view):
        membership = Membership.objects.filter(
            organization__public_id=view.kwargs["organization_id"],
            user=request.user,
        ).first()
        if membership is None:
            raise NotFound
        if self.allowed_roles is None:
            return True
        # True → allowed; False → DRF returns 403 with `message`
        return membership.role in self.allowed_roles


class IsOrganizationAdmin(IsOrganizationMember):
    """Member with owner or admin role."""

    allowed_roles = {MembershipRole.OWNER, MembershipRole.ADMIN}
