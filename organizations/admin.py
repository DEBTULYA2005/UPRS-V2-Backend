from django.contrib import admin
from .models import Organization, Membership, Invitation

class MembershipInline(admin.TabularInline):
    model = Membership
    extra = 0

@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "owner", "is_active", "created_at")
    search_fields = ("name", "slug", "owner__email")
    list_filter = ("is_active",)
    inlines = [MembershipInline]

@admin.register(Invitation)
class InvitationAdmin(admin.ModelAdmin):
    list_display = ("email", "organization", "role", "expires_at", "accepted_at")
    readonly_fields = ("token_hash", "created_at", "accepted_at")
    search_fields = ("email", "organization__name")
