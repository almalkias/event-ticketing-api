from rest_framework.exceptions import NotFound
from rest_framework.permissions import BasePermission

from organizations.models import Membership


class IsOrganizationMember(BasePermission):
    """The user must be a member of the organization in the URL (organization_id)."""

    def has_permission(self, request, view):
        is_member = Membership.objects.filter(
            organization__public_id=view.kwargs["organization_id"],
            user=request.user,
        ).exists()
        if not is_member:
            raise NotFound
        return True
