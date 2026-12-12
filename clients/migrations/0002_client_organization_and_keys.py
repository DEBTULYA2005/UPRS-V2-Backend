import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

def attach_legacy_clients(apps, schema_editor):
    Client = apps.get_model("clients", "Client")
    Organization = apps.get_model("organizations", "Organization")
    Membership = apps.get_model("organizations", "Membership")
    User = apps.get_model("auth", "User")
    owner, created = User.objects.get_or_create(username="uprs-legacy-owner", defaults={"email":"legacy-owner@uprs.invalid", "is_staff":True, "is_superuser":True, "is_active":True})
    if created:
        owner.password = "!"  # Django unusable-password marker
        owner.save(update_fields=["password"])
    for client in Client.objects.filter(organization__isnull=True).iterator():
        base = "legacy-application-" + str(client.pk)
        org = Organization.objects.create(name=f"Legacy: {client.name}", slug=base, owner=owner, description="Automatically created during UPRS V2 migration.")
        Membership.objects.create(organization=org, user=owner, role="admin")
        client.organization_id = org.pk
        client.save(update_fields=["organization"])

def detach_legacy_clients(apps, schema_editor):
    Client = apps.get_model("clients", "Client")
    Client.objects.update(organization=None)

class Migration(migrations.Migration):
    dependencies = [("clients","0001_initial"),("organizations","0001_initial"),("auth","0012_alter_user_first_name_max_length")]
    operations = [
        migrations.AddField(model_name="client",name="organization",field=models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.CASCADE,related_name="applications",to="organizations.organization")),
        migrations.AddField(model_name="client",name="website_url",field=models.URLField(blank=True,default="")),
        migrations.AddField(model_name="client",name="industry",field=models.CharField(blank=True,default="general",max_length=60)),
        migrations.AddField(model_name="client",name="description",field=models.TextField(blank=True,default="")),
        migrations.AddField(model_name="client",name="status",field=models.CharField(choices=[("active","Active"),("suspended","Suspended"),("archived","Archived")],default="active",max_length=16)),
        migrations.RunPython(attach_legacy_clients, detach_legacy_clients),
        migrations.CreateModel(name="ApplicationAPIKey",fields=[("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),("prefix",models.CharField(editable=False,max_length=32,unique=True)),("key_hash",models.CharField(editable=False,max_length=64)),("label",models.CharField(default="Default key",max_length=80)),("created_at",models.DateTimeField(auto_now_add=True)),("last_used_at",models.DateTimeField(blank=True,null=True)),("expires_at",models.DateTimeField(blank=True,null=True)),("revoked_at",models.DateTimeField(blank=True,null=True)),("client",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name="api_keys",to="clients.client")),("created_by",models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,to=settings.AUTH_USER_MODEL))]),
    ]
