from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication
from organizations.models import Membership
from clients.models import Client
from .models import SchemaTemplate, ContentSchema, SchemaAttribute
from .serializers import SchemaTemplateSerializer, ContentSchemaSerializer

class DashboardAPIView(APIView):
    authentication_classes=[JWTAuthentication]
    permission_classes=[permissions.IsAuthenticated]
    def get_client(self, request, app_id):
        return get_object_or_404(Client, pk=app_id, organization__memberships__user=request.user, organization__memberships__is_active=True)
    def can_edit(self, request, client):
        return Membership.objects.filter(organization=client.organization,user=request.user,is_active=True,role__in=["admin","developer"]).exists()

class TemplateListView(DashboardAPIView):
    def get(self, request):
        return Response(SchemaTemplateSerializer(SchemaTemplate.objects.filter(is_active=True),many=True).data)

class SchemaListCreateView(DashboardAPIView):
    def get(self, request, app_id):
        client=self.get_client(request,app_id)
        return Response(ContentSchemaSerializer(ContentSchema.objects.filter(client=client),many=True).data)
    def post(self, request, app_id):
        client=self.get_client(request,app_id)
        if not self.can_edit(request,client): return Response({"detail":"Developer or Admin role required."},status=403)
        serializer=ContentSchemaSerializer(data=request.data); serializer.is_valid(raise_exception=True)
        latest=ContentSchema.objects.filter(client=client).order_by("-version").first()
        schema=serializer.save(client=client,version=(latest.version+1 if latest else 1))
        for i,a in enumerate(schema.definition.get("attributes",[])):
            SchemaAttribute.objects.create(schema=schema,key=a["key"],label=a.get("label",a["key"]),data_type=a["type"],required=a.get("required",False),searchable=a.get("searchable",True),weight=a.get("weight",1),position=i)
        return Response(ContentSchemaSerializer(schema).data,status=201)

class SchemaPublishView(DashboardAPIView):
    def post(self, request, app_id, schema_id):
        client=self.get_client(request,app_id)
        if not self.can_edit(request,client): return Response({"detail":"Developer or Admin role required."},status=403)
        schema=get_object_or_404(ContentSchema,pk=schema_id,client=client)
        ContentSchema.objects.filter(client=client,is_active=True).update(is_active=False)
        schema.is_active=True; schema.published_at=timezone.now(); schema.save(update_fields=["is_active","published_at"])
        return Response(ContentSchemaSerializer(schema).data)
