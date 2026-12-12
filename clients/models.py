import hashlib
import hmac
import secrets

from django.db import models

KEY_PREFIX_LABEL = "urs_"


def _hash_key(raw_key: str) -> str:
    # API keys are 256-bit random values, so a plain SHA-256 is appropriate
    # (slow password hashes are only needed for low-entropy secrets).
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


class Client(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        SUSPENDED = "suspended", "Suspended"
        ARCHIVED = "archived", "Archived"

    organization = models.ForeignKey("organizations.Organization", null=True, blank=True, on_delete=models.CASCADE, related_name="applications")
    website_url = models.URLField(blank=True, default="")
    industry = models.CharField(max_length=60, blank=True, default="general")
    description = models.TextField(blank=True, default="")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    """An independent application (e-commerce site, reels app, ...) using the API.

    The raw API key is shown ONCE when generated and is never stored: only its
    SHA-256 hash and a short non-secret prefix (used for lookup) are saved.
    """

    name = models.CharField(max_length=150)
    key_prefix = models.CharField(max_length=32, unique=True, editable=False)
    key_hash = models.CharField(max_length=64, editable=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def set_new_api_key(self) -> str:
        """Generate a new key, store its hash, and return the raw key (show it once!).

        Does not call save(); the caller saves the instance.
        """
        while True:
            prefix = KEY_PREFIX_LABEL + secrets.token_hex(4)
            if not Client.objects.filter(key_prefix=prefix).exclude(pk=self.pk).exists() and not ApplicationAPIKey.objects.filter(prefix=prefix).exists():
                break
        raw_key = f"{prefix}.{secrets.token_urlsafe(32)}"
        self.key_prefix = prefix
        self.key_hash = _hash_key(raw_key)
        return raw_key

    @classmethod
    def create_with_key(cls, name: str):
        client = cls(name=name)
        raw_key = client.set_new_api_key()
        client.save()
        return client, raw_key

    @classmethod
    def authenticate_key(cls, raw_key: str):
        """Return the active Client for this raw key, or None."""
        if not raw_key or "." not in raw_key:
            return None
        prefix = raw_key.split(".", 1)[0]
        client = cls.objects.filter(key_prefix=prefix).first()
        if client is not None and client.is_active and hmac.compare_digest(client.key_hash, _hash_key(raw_key)):
            return client
        # V2 supports multiple independently revocable keys per application.
        key = ApplicationAPIKey.objects.select_related("client").filter(
            prefix=prefix, revoked_at__isnull=True
        ).first()
        if key is None or not key.client.is_active:
            return None
        from django.utils import timezone
        if key.expires_at and key.expires_at <= timezone.now():
            return None
        if not hmac.compare_digest(key.key_hash, _hash_key(raw_key)):
            return None
        key.last_used_at = timezone.now()
        key.save(update_fields=["last_used_at"])
        return key.client


class ApplicationAPIKey(models.Model):
    """A revocable, hashed API credential. Raw keys are returned only once."""
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="api_keys")
    prefix = models.CharField(max_length=32, unique=True, editable=False)
    key_hash = models.CharField(max_length=64, editable=False)
    label = models.CharField(max_length=80, default="Default key")
    created_by = models.ForeignKey("auth.User", null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    @classmethod
    def issue(cls, client, created_by=None, label="Default key"):
        while True:
            prefix = KEY_PREFIX_LABEL + secrets.token_hex(4)
            if not cls.objects.filter(prefix=prefix).exists() and not Client.objects.filter(key_prefix=prefix).exists():
                break
        raw = f"{prefix}.{secrets.token_urlsafe(32)}"
        obj = cls.objects.create(client=client, prefix=prefix, key_hash=_hash_key(raw), created_by=created_by, label=label)
        return obj, raw

    def revoke(self):
        from django.utils import timezone
        self.revoked_at = timezone.now()
        self.save(update_fields=["revoked_at"])
