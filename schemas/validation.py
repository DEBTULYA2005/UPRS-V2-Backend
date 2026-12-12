from datetime import date
from rest_framework import serializers


def validate_metadata(client, metadata):
    """Validate metadata against the application's currently published schema.

    Applications without a published schema remain backward compatible.
    Unknown keys are allowed so a newer client can safely stage fields before
    publishing its next schema version; declared required/type rules are enforced.
    """
    if not isinstance(metadata, dict):
        raise serializers.ValidationError("metadata must be a JSON object.")
    schema = client.schemas.filter(is_active=True).first()
    if not schema:
        return metadata
    attrs = schema.definition.get("attributes", [])
    errors = {}
    for attr in attrs:
        key = attr.get("key")
        if not key:
            continue
        value = metadata.get(key)
        if value in (None, ""):
            if attr.get("required", False):
                errors[key] = "This attribute is required."
            continue
        kind = attr.get("type", "text")
        valid = True
        if kind == "text": valid = isinstance(value, str)
        elif kind == "number": valid = isinstance(value, (int, float)) and not isinstance(value, bool)
        elif kind == "boolean": valid = isinstance(value, bool)
        elif kind == "list": valid = isinstance(value, list)
        elif kind == "date":
            try: date.fromisoformat(str(value)); valid = True
            except ValueError: valid = False
        if not valid:
            errors[key] = f"Expected value of type {kind}."
    if errors:
        raise serializers.ValidationError(errors)
    return metadata
