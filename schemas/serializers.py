from rest_framework import serializers
from .models import SchemaTemplate, ContentSchema, SchemaAttribute

class SchemaTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = SchemaTemplate
        fields = ["id", "key", "name", "industry", "description", "definition"]

class SchemaAttributeSerializer(serializers.ModelSerializer):
    class Meta:
        model = SchemaAttribute
        fields = ["id", "key", "label", "data_type", "required", "searchable", "weight", "position"]

class ContentSchemaSerializer(serializers.ModelSerializer):
    attributes = SchemaAttributeSerializer(many=True, read_only=True)
    class Meta:
        model = ContentSchema
        fields = ["id", "client", "name", "version", "definition", "is_active", "created_at", "published_at", "attributes"]
        read_only_fields = ["id", "version", "is_active", "created_at", "published_at", "attributes", "client"]

    def validate_definition(self, value):
        attrs = value.get("attributes", []) if isinstance(value, dict) else None
        if not isinstance(attrs, list): raise serializers.ValidationError("definition.attributes must be a list.")
        seen=set()
        for item in attrs:
            if not isinstance(item, dict) or not item.get("key") or not item.get("type"):
                raise serializers.ValidationError("Each attribute needs key and type.")
            if item["key"] in seen: raise serializers.ValidationError("Attribute keys must be unique.")
            seen.add(item["key"])
            if item["type"] not in {"text", "number", "boolean", "date", "list"}:
                raise serializers.ValidationError(f"Unsupported type for {item['key']}.")
            weight=item.get("weight",1)
            if not isinstance(weight,(int,float)) or weight < 0 or weight > 10:
                raise serializers.ValidationError("Attribute weight must be between 0 and 10.")
        return value
