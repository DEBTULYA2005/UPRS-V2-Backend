import django.db.models.deletion
from django.db import migrations, models

def seed_templates(apps, schema_editor):
    Template=apps.get_model("schemas","SchemaTemplate")
    rows=[
      ("ecommerce","E-commerce","ecommerce",{"attributes":[{"key":"brand","label":"Brand","type":"text","required":False,"searchable":True,"weight":1.0},{"key":"material","label":"Material","type":"text","required":False,"searchable":True,"weight":1.5},{"key":"price","label":"Price","type":"number","required":False,"searchable":False,"weight":0.5},{"key":"color","label":"Color","type":"text","required":False,"searchable":True,"weight":1.0}]}),
      ("education","Education","education",{"attributes":[{"key":"subject","label":"Subject","type":"text","required":False,"searchable":True,"weight":1.5},{"key":"level","label":"Level","type":"text","required":False,"searchable":True,"weight":1.5},{"key":"duration","label":"Duration","type":"number","required":False,"searchable":False,"weight":0.5}]}),
      ("entertainment","Entertainment","entertainment",{"attributes":[{"key":"genre","label":"Genre","type":"text","required":False,"searchable":True,"weight":1.5},{"key":"language","label":"Language","type":"text","required":False,"searchable":True,"weight":1.0},{"key":"year","label":"Year","type":"number","required":False,"searchable":False,"weight":0.5}]}),
      ("publishing","Blogging & Publishing","publishing",{"attributes":[{"key":"author","label":"Author","type":"text","required":False,"searchable":True,"weight":1.0},{"key":"tags","label":"Tags","type":"list","required":False,"searchable":True,"weight":1.5}]}),
      ("general","General Content","general",{"attributes":[{"key":"tags","label":"Tags","type":"list","required":False,"searchable":True,"weight":1.0}]}),
    ]
    for key,name,industry,definition in rows:
      Template.objects.get_or_create(key=key,defaults={"name":name,"industry":industry,"definition":definition,"description":f"Starter schema for {name.lower()} applications."})

class Migration(migrations.Migration):
    initial=True
    dependencies=[("clients","0002_client_organization_and_keys")]
    operations=[
      migrations.CreateModel(name="SchemaTemplate",fields=[("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),("key",models.SlugField(unique=True)),("name",models.CharField(max_length=100)),("industry",models.CharField(max_length=60)),("description",models.TextField(blank=True)),("definition",models.JSONField(default=dict)),("is_active",models.BooleanField(default=True))],options={"ordering":["name"]}),
      migrations.CreateModel(name="ContentSchema",fields=[("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),("name",models.CharField(max_length=120)),("version",models.PositiveIntegerField(default=1)),("definition",models.JSONField(default=dict)),("is_active",models.BooleanField(default=False)),("created_at",models.DateTimeField(auto_now_add=True)),("published_at",models.DateTimeField(blank=True,null=True)),("client",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name="schemas",to="clients.client"))],options={"ordering":["-version"]}),
      migrations.CreateModel(name="SchemaAttribute",fields=[("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),("key",models.SlugField(max_length=64)),("label",models.CharField(max_length=100)),("data_type",models.CharField(choices=[("text","Text"),("number","Number"),("boolean","Boolean"),("date","Date"),("list","List")],default="text",max_length=12)),("required",models.BooleanField(default=False)),("searchable",models.BooleanField(default=True)),("weight",models.FloatField(default=1.0)),("position",models.PositiveSmallIntegerField(default=0)),("schema",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name="attributes",to="schemas.contentschema"))],options={"ordering":["position","id"]}),
      migrations.RunPython(seed_templates, migrations.RunPython.noop),
      migrations.AddConstraint(model_name="contentschema",constraint=models.UniqueConstraint(fields=("client","version"),name="unique_schema_version_per_client")),
      migrations.AddConstraint(model_name="schemaattribute",constraint=models.UniqueConstraint(fields=("schema","key"),name="unique_schema_attribute_key")),
    ]
