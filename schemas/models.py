from django.db import models
from clients.models import Client

class SchemaTemplate(models.Model):
    key = models.SlugField(unique=True)
    name = models.CharField(max_length=100)
    industry = models.CharField(max_length=60)
    description = models.TextField(blank=True)
    definition = models.JSONField(default=dict)
    is_active = models.BooleanField(default=True)
    class Meta:
        ordering = ["name"]
    def __str__(self): return self.name

class ContentSchema(models.Model):
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="schemas")
    name = models.CharField(max_length=120)
    version = models.PositiveIntegerField(default=1)
    definition = models.JSONField(default=dict)
    is_active = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    published_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["client", "version"], name="unique_schema_version_per_client")]
        ordering = ["-version"]
    def __str__(self): return f"{self.client.name}: {self.name} v{self.version}"

class SchemaAttribute(models.Model):
    class DataType(models.TextChoices):
        TEXT="text", "Text"
        NUMBER="number", "Number"
        BOOLEAN="boolean", "Boolean"
        DATE="date", "Date"
        LIST="list", "List"
    schema = models.ForeignKey(ContentSchema, on_delete=models.CASCADE, related_name="attributes")
    key = models.SlugField(max_length=64)
    label = models.CharField(max_length=100)
    data_type = models.CharField(max_length=12, choices=DataType.choices, default=DataType.TEXT)
    required = models.BooleanField(default=False)
    searchable = models.BooleanField(default=True)
    weight = models.FloatField(default=1.0)
    position = models.PositiveSmallIntegerField(default=0)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["schema", "key"], name="unique_schema_attribute_key")]
        ordering = ["position", "id"]
