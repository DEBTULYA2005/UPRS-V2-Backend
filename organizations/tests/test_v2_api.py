from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from clients.models import Client
from content.models import Content
from organizations.models import Membership

User=get_user_model()

class UPRSV2AccountTests(APITestCase):
    def test_registration_creates_org_admin_and_tokens(self):
        response=self.client.post("/api/v1/auth/register/",{
            "name":"Test Owner","email":"owner@example.test","password":"Long-Enough-Password-123!",
            "organization_name":"Example Labs"
        },format="json")
        self.assertEqual(response.status_code,201)
        user=User.objects.get(email="owner@example.test")
        membership=Membership.objects.get(user=user)
        self.assertEqual(membership.role,Membership.Role.ADMIN)
        self.assertIn("access",response.data)
        self.assertIn("refresh",response.data)

    def test_application_creation_issues_one_time_key(self):
        user=User.objects.create_user(username="owner@example.test",email="owner@example.test",password="Long-Enough-Password-123!")
        from organizations.models import Organization
        org=Organization.objects.create(name="Example",slug="example",owner=user)
        Membership.objects.create(organization=org,user=user,role="admin")
        self.client.force_authenticate(user=user)
        response=self.client.post("/api/v1/applications/",{"organization_id":org.id,"name":"Shop","industry":"ecommerce","website_url":"https://shop.example.test"},format="json")
        self.assertEqual(response.status_code,201)
        self.assertTrue(response.data["api_key"].startswith("urs_"))
        self.assertEqual(Client.objects.filter(organization=org).count(),1)

    def test_content_is_scoped_to_api_key_application(self):
        a,ka=Client.create_with_key("A")
        b,kb=Client.create_with_key("B")
        Content.objects.create(client=b,content_id="secret",title="Private item")
        self.client.credentials(HTTP_X_API_KEY=ka)
        response=self.client.get("/api/content/secret/")
        self.assertEqual(response.status_code,404)
