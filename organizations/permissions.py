from rest_framework.permissions import BasePermission
from .models import Membership

class IsOrganizationMember(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        org = obj if hasattr(obj, "memberships") else getattr(obj, "organization", None)
        return bool(org and Membership.objects.filter(organization=org, user=request.user, is_active=True).exists())

class OrganizationRolePermission(BasePermission):
    allowed_roles = {"admin", "developer"}
    def has_permission(self, request, view):
        org_id = view.kwargs.get("organization_id") or request.data.get("organization")
        if not org_id:
            return request.user.is_authenticated
        return Membership.objects.filter(organization_id=org_id, user=request.user, is_active=True, role__in=self.allowed_roles).exists()
