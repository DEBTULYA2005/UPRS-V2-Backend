from django.urls import path
from .views import RegisterView, MeView, OrganizationListView, OrganizationDetailView, MemberListView, InviteMemberView, ApplicationListCreateView, ApplicationDetailView, ApplicationKeyView, AcceptInvitationView, MemberDetailView

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/me/", MeView.as_view(), name="me"),
    path("invitations/accept/", AcceptInvitationView.as_view(), name="invitation-accept"),
    path("organizations/", OrganizationListView.as_view(), name="organizations"),
    path("organizations/<int:pk>/", OrganizationDetailView.as_view(), name="organization-detail"),
    path("organizations/<int:organization_id>/members/", MemberListView.as_view(), name="organization-members"),
    path("organizations/<int:organization_id>/members/<int:member_id>/", MemberDetailView.as_view(), name="organization-member-detail"),
    path("organizations/<int:organization_id>/invitations/", InviteMemberView.as_view(), name="organization-invite"),
    path("applications/", ApplicationListCreateView.as_view(), name="applications"),
    path("applications/<int:pk>/", ApplicationDetailView.as_view(), name="application-detail"),
    path("applications/<int:pk>/keys/", ApplicationKeyView.as_view(), name="application-keys"),
    path("applications/<int:pk>/keys/<int:key_id>/", ApplicationKeyView.as_view(), name="application-key-detail"),
]
