from django.contrib.auth import get_user_model
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.text import slugify
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.tokens import RefreshToken
from .models import Organization, Membership, Invitation
from .serializers import RegisterSerializer, OrganizationSerializer, MembershipSerializer, InvitationSerializer, ApplicationSerializer
from clients.models import Client

User = get_user_model()

class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    def post(self, request):
        serializer = RegisterSerializer(data=request.data); serializer.is_valid(raise_exception=True)
        user = serializer.save(); refresh = RefreshToken.for_user(user)
        return Response({"user": {"id": user.id, "email": user.email, "name": user.first_name}, "access": str(refresh.access_token), "refresh": str(refresh)}, status=201)

class MeView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [permissions.IsAuthenticated]
    def get(self, request):
        memberships = Membership.objects.filter(user=request.user, is_active=True).select_related("organization")
        return Response({"id": request.user.id, "email": request.user.email, "name": request.user.first_name, "organizations": OrganizationSerializer([m.organization for m in memberships], many=True, context={"request": request}).data})

class OrganizationListView(generics.ListAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = OrganizationSerializer
    def get_queryset(self):
        return Organization.objects.filter(memberships__user=self.request.user, memberships__is_active=True).distinct()

class OrganizationDetailView(generics.RetrieveUpdateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = OrganizationSerializer
    def get_queryset(self):
        return Organization.objects.filter(memberships__user=self.request.user, memberships__is_active=True).distinct()
    def update(self, request, *args, **kwargs):
        org = self.get_object()
        if not Membership.objects.filter(organization=org, user=request.user, role=Membership.Role.ADMIN, is_active=True).exists():
            return Response({"detail":"Admin role required."}, status=403)
        return super().update(request, *args, **kwargs)

class MemberListView(generics.ListAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = MembershipSerializer
    def get_queryset(self):
        org = get_object_or_404(Organization, pk=self.kwargs["organization_id"], memberships__user=self.request.user, memberships__is_active=True)
        return Membership.objects.filter(organization=org).select_related("user")

class InviteMemberView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request, organization_id):
        org = get_object_or_404(Organization, pk=organization_id, memberships__user=request.user, memberships__is_active=True)
        if not Membership.objects.filter(organization=org, user=request.user, role=Membership.Role.ADMIN, is_active=True).exists():
            return Response({"detail":"Admin role required."}, status=403)
        email = str(request.data.get("email", "")).strip().lower()
        role = request.data.get("role", Membership.Role.DEVELOPER)
        if not email or role not in {Membership.Role.DEVELOPER, Membership.Role.VIEWER, Membership.Role.ADMIN}:
            return Response({"detail":"Valid email and role are required."}, status=400)
        user = User.objects.filter(email__iexact=email).first()
        if user and Membership.objects.filter(organization=org, user=user).exists():
            return Response({"detail":"User is already a member."}, status=409)
        invitation, token = Invitation.issue(organization=org, email=email, role=role, invited_by=request.user)
        # Email delivery is intentionally delegated to configured email service in a later deployment step.
        return Response({"invitation": InvitationSerializer(invitation).data, "invitation_token": token, "delivery":"manual_or_configured_email"}, status=201)

class ApplicationListCreateView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [permissions.IsAuthenticated]
    def get(self, request):
        qs = Client.objects.filter(organization__memberships__user=request.user, organization__memberships__is_active=True).distinct()
        organization_id=request.query_params.get("organization_id")
        if organization_id:
            qs=qs.filter(organization_id=organization_id)
        return Response(ApplicationSerializer(qs, many=True).data)
    def post(self, request):
        org_id = request.data.get("organization_id")
        membership = Membership.objects.filter(organization_id=org_id, user=request.user, is_active=True, role__in=["admin", "developer"]).select_related("organization").first()
        if not membership: return Response({"detail":"Organization access denied."}, status=403)
        serializer = ApplicationSerializer(data=request.data); serializer.is_valid(raise_exception=True)
        client = Client(organization=membership.organization, **serializer.validated_data)
        raw_key = client.set_new_api_key(); client.save()
        return Response({"application":ApplicationSerializer(client).data, "api_key":raw_key, "warning":"Copy this key now. It will not be shown again."}, status=201)

class ApplicationDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [permissions.IsAuthenticated]
    def _get(self, request, pk):
        return get_object_or_404(Client, pk=pk, organization__memberships__user=request.user, organization__memberships__is_active=True)
    def get(self, request, pk): return Response(ApplicationSerializer(self._get(request, pk)).data)
    def patch(self, request, pk):
        client=self._get(request,pk)
        if not Membership.objects.filter(organization=client.organization,user=request.user,is_active=True,role__in=["admin","developer"]).exists(): return Response({"detail":"Insufficient role."},status=403)
        serializer=ApplicationSerializer(client,data=request.data,partial=True); serializer.is_valid(raise_exception=True); serializer.save(); return Response(serializer.data)
    def delete(self, request, pk):
        client=self._get(request,pk)
        if not Membership.objects.filter(organization=client.organization,user=request.user,is_active=True,role="admin").exists(): return Response({"detail":"Admin role required."},status=403)
        client.status="archived"; client.is_active=False; client.save(update_fields=["status","is_active"])
        return Response(status=204)
    def post(self, request, pk):
        client=self._get(request,pk)
        if not Membership.objects.filter(organization=client.organization,user=request.user,is_active=True,role="admin").exists(): return Response({"detail":"Admin role required."},status=403)
        action=request.data.get("action")
        if action not in {"activate","suspend"}: return Response({"detail":"action must be activate or suspend"},status=400)
        client.is_active=(action=="activate"); client.status="active" if client.is_active else "suspended"; client.save(update_fields=["is_active","status"])
        return Response(ApplicationSerializer(client).data)


from clients.models import ApplicationAPIKey
from rest_framework_simplejwt.authentication import JWTAuthentication

class ApplicationKeyView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [permissions.IsAuthenticated]
    def _client(self, request, pk):
        return get_object_or_404(Client, pk=pk, organization__memberships__user=request.user, organization__memberships__is_active=True)
    def get(self, request, pk):
        client=self._client(request,pk)
        keys=client.api_keys.all().order_by("-created_at")
        rows=[{"id":k.id,"prefix":k.prefix,"label":k.label,"created_at":k.created_at,"last_used_at":k.last_used_at,"expires_at":k.expires_at,"revoked_at":k.revoked_at} for k in keys]
        rows.append({"id":0,"prefix":client.key_prefix,"label":"Initial application key","created_at":client.created_at,"last_used_at":None,"expires_at":None,"revoked_at":None})
        return Response(rows)
    def post(self, request, pk):
        client=self._client(request,pk)
        if not Membership.objects.filter(organization=client.organization,user=request.user,is_active=True,role="admin").exists(): return Response({"detail":"Admin role required to manage API keys."},status=403)
        key,raw=ApplicationAPIKey.issue(client,created_by=request.user,label=request.data.get("label") or "Dashboard key")
        return Response({"id":key.id,"prefix":key.prefix,"label":key.label,"api_key":raw,"warning":"Copy this key now. It cannot be retrieved later."},status=201)
    def delete(self, request, pk, key_id=None):
        client=self._client(request,pk)
        if not Membership.objects.filter(organization=client.organization,user=request.user,is_active=True,role="admin").exists(): return Response({"detail":"Admin role required."},status=403)
        if key_id == 0:
            client.set_new_api_key()  # invalidate the original key; replacement is intentionally not exposed
            client.save(update_fields=["key_prefix", "key_hash"])
        else:
            key=get_object_or_404(ApplicationAPIKey,pk=key_id,client=client)
            key.revoke()
        return Response({"status":"revoked"})



class AcceptInvitationView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request):
        token=str(request.data.get("token", ""))
        if not token: return Response({"detail":"Invitation token is required."},status=400)
        token_hash=Invitation.hash_token(token)
        invitation=Invitation.objects.select_related("organization").filter(token_hash=token_hash).first()
        if not invitation or not invitation.is_valid: return Response({"detail":"Invitation is invalid or expired."},status=400)
        if request.user.email.lower()!=invitation.email.lower(): return Response({"detail":"Sign in with the invited email address."},status=403)
        membership,created=Membership.objects.get_or_create(organization=invitation.organization,user=request.user,defaults={"role":invitation.role})
        if not created: membership.role=invitation.role; membership.is_active=True; membership.save(update_fields=["role","is_active"])
        invitation.accepted_at=timezone.now(); invitation.save(update_fields=["accepted_at"])
        return Response({"status":"accepted","organization_id":invitation.organization_id,"role":membership.role})

class MemberDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [permissions.IsAuthenticated]
    def _membership(self, request, organization_id, member_id):
        org=get_object_or_404(Organization,pk=organization_id,memberships__user=request.user,memberships__is_active=True)
        if not Membership.objects.filter(organization=org,user=request.user,role=Membership.Role.ADMIN,is_active=True).exists():
            return None, Response({"detail":"Admin role required."},status=403)
        return get_object_or_404(Membership,pk=member_id,organization=org), None
    def patch(self, request, organization_id, member_id):
        member,error=self._membership(request,organization_id,member_id)
        if error: return error
        role=request.data.get("role")
        if role not in Membership.Role.values: return Response({"detail":"Invalid role."},status=400)
        if member.role==Membership.Role.ADMIN and role!=Membership.Role.ADMIN and Membership.objects.filter(organization=member.organization,role=Membership.Role.ADMIN,is_active=True).count()<=1:
            return Response({"detail":"An organization must retain at least one active Admin."},status=400)
        member.role=role; member.save(update_fields=["role"])
        return Response(MembershipSerializer(member).data)
    def delete(self, request, organization_id, member_id):
        member,error=self._membership(request,organization_id,member_id)
        if error: return error
        if member.role==Membership.Role.ADMIN and Membership.objects.filter(organization=member.organization,role=Membership.Role.ADMIN,is_active=True).count()<=1:
            return Response({"detail":"An organization must retain at least one active Admin."},status=400)
        member.delete(); return Response(status=204)
