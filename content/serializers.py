from rest_framework import serializers

from .models import Content, content_id_validator
from schemas.validation import validate_metadata


class ContentSerializer(serializers.ModelSerializer):
    content_id = serializers.CharField(max_length=100, validators=[content_id_validator])

    class Meta:
        model = Content
        fields = [
            "content_id", "title", "category", "description",
            "image_url", "metadata", "schema_version", "is_active", "created_at",
        ]
        read_only_fields = ["created_at", "schema_version"]

    def validate_metadata(self, value):
        return validate_metadata(self.context["request"].auth, value)

    def validate_title(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Title cannot be blank.")
        return value

    def validate_content_id(self, value):
        # The client always comes from the authenticated API key, never from the body.
        client = self.context["request"].auth
        qs = Content.objects.filter(client=client, content_id=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Content with this content_id already exists for your account.")
        return value
