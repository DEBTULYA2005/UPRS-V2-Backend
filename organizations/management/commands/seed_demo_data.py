from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils.text import slugify
from organizations.models import Organization, Membership
from clients.models import Client
from content.models import Content
from schemas.models import ContentSchema, SchemaTemplate
from interactions.models import UserProfile, Interaction

User=get_user_model()
TEMPLATES={
 "ecommerce": {"name":"E-commerce","industry":"ecommerce","attributes":[{"key":"brand","label":"Brand","type":"text","searchable":True,"weight":1.0},{"key":"material","label":"Material","type":"text","searchable":True,"weight":1.5},{"key":"price","label":"Price","type":"number","searchable":False,"weight":0.5},{"key":"color","label":"Color","type":"text","searchable":True,"weight":1.0}]},
 "education": {"name":"Education","industry":"education","attributes":[{"key":"level","label":"Level","type":"text","searchable":True,"weight":1.5},{"key":"subject","label":"Subject","type":"text","searchable":True,"weight":1.5},{"key":"duration","label":"Duration","type":"number","searchable":False,"weight":0.5}]},
 "entertainment": {"name":"Entertainment","industry":"entertainment","attributes":[{"key":"genre","label":"Genre","type":"text","searchable":True,"weight":1.5},{"key":"language","label":"Language","type":"text","searchable":True,"weight":1.0},{"key":"year","label":"Year","type":"number","searchable":False,"weight":0.5}]},
}
DATA={
 "fashion":[("F001","Blue Cotton Saree","Saree","Traditional handloom cotton saree",{"brand":"Aarohi","material":"Cotton","price":1299,"color":"Blue"}),("F002","Red Silk Saree","Saree","Elegant festive silk saree",{"brand":"Aarohi","material":"Silk","price":2999,"color":"Red"}),("F003","Cotton Kurti","Kurti","Comfortable daily wear kurti",{"brand":"Mira","material":"Cotton","price":799,"color":"Blue"}),("F004","Printed Dupatta","Dupatta","Lightweight printed dupatta",{"brand":"Mira","material":"Cotton","price":399,"color":"Yellow"})],
 "learn":[("C001","Python Fundamentals","Programming","Learn Python programming from basics",{"level":"Beginner","subject":"Python","duration":30}),("C002","Advanced Python","Programming","Advanced Python and object oriented programming",{"level":"Advanced","subject":"Python","duration":45}),("C003","Java Programming","Programming","Core Java and object oriented programming",{"level":"Beginner","subject":"Java","duration":40}),("C004","Database Management","Database","Learn SQL and relational database concepts",{"level":"Intermediate","subject":"DBMS","duration":25})],
 "cinema":[("M001","The Hidden Clue","Mystery","A detective investigates a mysterious disappearance",{"genre":"Mystery Thriller","language":"Bengali","year":2024}),("M002","Midnight Secret","Thriller","A suspenseful story about a hidden secret",{"genre":"Thriller","language":"Bengali","year":2023}),("M003","The Last Journey","Drama","An emotional family drama",{"genre":"Drama","language":"Hindi","year":2022}),("M004","Silent Witness","Crime","A crime investigation with unexpected twists",{"genre":"Crime Thriller","language":"English","year":2025})]
}
class Command(BaseCommand):
    help="Create a local UPRS demo organization, three applications, schemas and sample content."
    def add_arguments(self,parser):
        parser.add_argument("--email",default="demo@uprs.local")
        parser.add_argument("--password",default="ChangeMe-12345!")
        parser.add_argument("--reset",action="store_true")
    def handle(self,*args,**opts):
        email=opts["email"].lower(); user,created=User.objects.get_or_create(username=email,defaults={"email":email,"first_name":"UPRS Demo Owner"})
        if created: user.set_password(opts["password"]); user.save()
        org, _=Organization.objects.get_or_create(slug="uprs-demo-lab",defaults={"name":"UPRS Demo Lab","owner":user,"description":"Three independent demo applications."})
        Membership.objects.get_or_create(organization=org,user=user,defaults={"role":"admin"})
        for slug,(app_name,industry) in {"fashion":("UPRS Fashion","ecommerce"),"learn":("UPRS Learn","education"),"cinema":("UPRS Cinema","entertainment")}.items():
            client=Client.objects.filter(organization=org,name=app_name).first()
            if client is None:
                client=Client(organization=org,name=app_name,industry=industry,website_url=f"http://localhost:{[5181,5182,5183][list(DATA).index(slug)]}")
                raw=client.set_new_api_key(); client.save()
                self.stdout.write(self.style.WARNING(f"{app_name} API KEY (save now): {raw}"))
            template=TEMPLATES[industry]
            schema=client.schemas.filter(is_active=True).first()
            if schema is None:
                latest=client.schemas.order_by("-version").first()
                schema=ContentSchema.objects.create(client=client,version=(latest.version+1 if latest else 1),name=template["name"],definition={"attributes":template["attributes"]},is_active=True)
            for cid,title,category,desc,meta in DATA[slug]:
                Content.objects.update_or_create(client=client,content_id=cid,defaults={"title":title,"category":category,"description":desc,"metadata":meta})
            # Seed deterministic sample interactions for demonstration.
            for n in range(1,4):
                user_profile,_=UserProfile.objects.get_or_create(client=client,external_user_id=f"demo-user-{n}")
                for idx,(cid,*_) in enumerate(DATA[slug][:n+1]):
                    content=Content.objects.get(client=client,content_id=cid)
                    event_type=["view","like","save"][n-1]
                    if not Interaction.objects.filter(client=client,user=user_profile,content=content,event_type=event_type).exists():
                        Interaction.objects.create(client=client,user=user_profile,content=content,event_type=event_type)
        self.stdout.write(self.style.SUCCESS("Demo organization and sample catalogues are ready."))
