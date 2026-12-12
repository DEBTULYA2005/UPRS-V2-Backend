from django.contrib.auth import get_user_model
from django.utils.text import slugify
from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from .models import Organization, Membership, Invitation
from clients.models import Client

User = get_user_model()

class RegisterSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=160)
    email = serializers.EmailField()
    password = serializers.CharField(min_length=10, write_only=True)
    organization_name = serializers.CharField(max_length=160)
    website = serializers.URLField(required=False, allow_blank=True)

    def validate_password(self, value):
        validate_password(value)
        return value

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value.lower()

    def create(self, validated):
        email = validated["email"]
        user = User.objects.create_user(username=email, email=email, password=validated["password"], first_name=validated["name"][:150])
        base = slugify(validated["organization_name"])[:150] or "organization"
        slug, suffix = base, 2
        while Organization.objects.filter(slug=slug).exists():
            slug = f"{base}-{suffix}"; suffix += 1
        org = Organization.objects.create(name=validated["organization_name"], slug=slug, owner=user, website=validated.get("website", ""))
        Membership.objects.create(organization=org, user=user, role=Membership.Role.ADMIN)
        return user

class OrganizationSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()
    class Meta:
        model = Organization
        fields = ["id", "name", "slug", "website", "description", "is_active", "created_at", "role"]
        read_only_fields = ["id", "slug", "is_active", "created_at", "role"]
    def get_role(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated: return None
        membership = obj.memberships.filter(user=request.user, is_active=True).first()
        return membership.role if membership else None

class MembershipSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    name = serializers.CharField(source="user.first_name", read_only=True)
    class Meta:
        model = Membership
        fields = ["id", "email", "name", "role", "is_active", "joined_at"]

class InvitationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Invitation
        fields = ["id", "email", "role", "expires_at", "accepted_at", "created_at"]
        read_only_fields = ["id", "expires_at", "accepted_at", "created_at"]

class ApplicationSerializer(serializers.ModelSerializer):
    organization_id = serializers.IntegerField(read_only=True)
    class Meta:
        model = Client
        fields = ["id", "organization_id", "name", "website_url", "industry", "description", "status", "is_active", "created_at"]
        read_only_fields = ["id", "status", "is_active", "created_at"]

    def validate_name(self, value):
        return value.strip()
