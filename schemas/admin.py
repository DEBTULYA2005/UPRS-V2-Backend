from django.contrib import admin
from .models import SchemaTemplate, ContentSchema, SchemaAttribute

class SchemaAttributeInline(admin.TabularInline):
    model=SchemaAttribute
    extra=0

@admin.register(SchemaTemplate)
class SchemaTemplateAdmin(admin.ModelAdmin):
    list_display=("name","key","industry","is_active")
    list_filter=("industry","is_active")

@admin.register(ContentSchema)
class ContentSchemaAdmin(admin.ModelAdmin):
    list_display=("client","name","version","is_active","created_at")
    list_filter=("is_active",)
    inlines=[SchemaAttributeInline]
