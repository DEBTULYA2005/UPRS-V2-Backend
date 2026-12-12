import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):
    initial = True
    dependencies = [("auth", "0012_alter_user_first_name_max_length")]
    operations = [
        migrations.CreateModel(name="Organization", fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),("name",models.CharField(max_length=160)),("slug",models.SlugField(max_length=180,unique=True)),("website",models.URLField(blank=True)),("description",models.TextField(blank=True)),("is_active",models.BooleanField(default=True)),("created_at",models.DateTimeField(auto_now_add=True)),("updated_at",models.DateTimeField(auto_now=True)),("owner",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="owned_organizations",to=settings.AUTH_USER_MODEL))], options={"ordering":["name"]}),
        migrations.CreateModel(name="Membership", fields=[("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),("role",models.CharField(choices=[("admin","Admin"),("developer","Developer"),("viewer","Viewer")],default="viewer",max_length=16)),("is_active",models.BooleanField(default=True)),("joined_at",models.DateTimeField(auto_now_add=True)),("organization",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name="memberships",to="organizations.organization")),("user",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name="organization_memberships",to=settings.AUTH_USER_MODEL))]),
        migrations.CreateModel(name="Invitation", fields=[("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),("email",models.EmailField(max_length=254)),("role",models.CharField(choices=[("admin","Admin"),("developer","Developer"),("viewer","Viewer")],default="developer",max_length=16)),("token_hash",models.CharField(editable=False,max_length=64,unique=True)),("expires_at",models.DateTimeField()),("accepted_at",models.DateTimeField(blank=True,null=True)),("created_at",models.DateTimeField(auto_now_add=True)),("invited_by",models.ForeignKey(null=True,on_delete=django.db.models.deletion.SET_NULL,to=settings.AUTH_USER_MODEL)),("organization",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name="invitations",to="organizations.organization"))]),
        migrations.AddConstraint(model_name="membership",constraint=models.UniqueConstraint(fields=("organization","user"),name="unique_org_membership")),
        migrations.AddIndex(model_name="membership",index=models.Index(fields=["user","is_active"],name="org_mem_user_active_idx")),
    ]
