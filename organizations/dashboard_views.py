from django.db.models import Count
from django.shortcuts import get_object_or_404
from rest_framework import permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication
from clients.models import Client
from content.models import Content
from interactions.models import Interaction, UserProfile
from .models import Membership
from schemas.validation import validate_metadata
from recommendations import services

class DashboardBase(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def client(self, request, app_id):
        return get_object_or_404(Client, pk=app_id, organization__memberships__user=request.user, organization__memberships__is_active=True)

    def can_edit(self, request, client):
        return Membership.objects.filter(organization=client.organization, user=request.user, is_active=True, role__in=["admin", "developer"]).exists()

class DashboardContentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Content
        fields = ["id", "content_id", "title", "category", "description", "image_url", "metadata", "schema_version", "is_active", "created_at"]
        read_only_fields = ["id", "schema_version", "created_at"]
    def validate_content_id(self, value):
        client = self.context["client"]
        qs = Content.objects.filter(client=client, content_id=value)
        if self.instance: qs = qs.exclude(pk=self.instance.pk)
        if qs.exists(): raise serializers.ValidationError("This content_id already exists in this application.")
        return value
    def validate_metadata(self, value):
        return validate_metadata(self.context["client"], value)

class DashboardContentListCreateView(DashboardBase):
    def get(self, request, app_id):
        client=self.client(request,app_id); qs=Content.objects.filter(client=client).order_by("-created_at")
        search=request.query_params.get("q")
        if search: qs=qs.filter(title__icontains=search)
        category=request.query_params.get("category")
        if category: qs=qs.filter(category__iexact=category)
        return Response(DashboardContentSerializer(qs[:500],many=True).data)
    def post(self, request, app_id):
        client=self.client(request,app_id)
        if not self.can_edit(request,client): return Response({"detail":"Developer or Admin role required."},status=403)
        serializer=DashboardContentSerializer(data=request.data,context={"client":client}); serializer.is_valid(raise_exception=True)
        schema=client.schemas.filter(is_active=True).first()
        obj=serializer.save(client=client,schema_version=schema.version if schema else 1)
        return Response(DashboardContentSerializer(obj).data,status=201)

class DashboardContentDetailView(DashboardBase):
    def patch(self, request, app_id, content_id):
        client=self.client(request,app_id)
        if not self.can_edit(request,client): return Response({"detail":"Developer or Admin role required."},status=403)
        obj=get_object_or_404(Content,client=client,content_id=content_id)
        serializer=DashboardContentSerializer(obj,data=request.data,partial=True,context={"client":client}); serializer.is_valid(raise_exception=True); schema=client.schemas.filter(is_active=True).first(); obj=serializer.save(schema_version=schema.version if schema else obj.schema_version)
        return Response(DashboardContentSerializer(obj).data)
    def delete(self, request, app_id, content_id):
        client=self.client(request,app_id)
        if not self.can_edit(request,client): return Response({"detail":"Developer or Admin role required."},status=403)
        obj=get_object_or_404(Content,client=client,content_id=content_id); obj.is_active=False; obj.save(update_fields=["is_active"])
        return Response(status=204)

class DashboardOverviewView(DashboardBase):
    def get(self, request, app_id):
        client=self.client(request,app_id)
        return Response({
            "application_id":client.pk,"application_name":client.name,
            "content_total":Content.objects.filter(client=client).count(),
            "content_active":Content.objects.filter(client=client,is_active=True).count(),
            "end_users":UserProfile.objects.filter(client=client).count(),
            "interactions":Interaction.objects.filter(client=client).count(),
            "interactions_by_type":list(Interaction.objects.filter(client=client).values("event_type").annotate(total=Count("id")).order_by("event_type")),
            "top_content":list(Content.objects.filter(client=client).annotate(interaction_count=Count("interactions")).order_by("-interaction_count").values("content_id","title","interaction_count")[:5]),
        })

class DashboardInteractionsView(DashboardBase):
    def get(self, request, app_id):
        client=self.client(request,app_id)
        qs=Interaction.objects.filter(client=client).select_related("user","content").order_by("-timestamp")[:200]
        return Response([{"id":x.id,"user_id":x.user.external_user_id,"content_id":x.content.content_id,"event_type":x.event_type,"weight":x.weight,"timestamp":x.timestamp} for x in qs])

class DashboardRecommendationTestView(DashboardBase):
    def get(self, request, app_id):
        client=self.client(request,app_id)
        strategy=request.query_params.get("strategy","personalized")
        top_k=min(max(int(request.query_params.get("top_k",8)),1),50)
        if strategy=="personalized":
            user_id=request.query_params.get("user_id","")
            if not user_id: return Response({"detail":"user_id is required."},status=400)
            name,results=services.personalized_recommendations(client,user_id,top_k)
        elif strategy=="similar":
            content_id=request.query_params.get("content_id","")
            if not content_id: return Response({"detail":"content_id is required."},status=400)
            outcome=services.similar_recommendations(client,content_id,top_k)
            if outcome is None: return Response({"detail":"Content not found."},status=404)
            name,results=outcome
        elif strategy=="popular":
            from recommendations.fallback import popular_content
            name,results="popular",popular_content(client,top_k)
        elif strategy=="recent":
            rows=Content.objects.filter(client=client,is_active=True).order_by("-created_at")[:top_k]
            name="recent"; results=[{"content_id":x.content_id,"title":x.title,"category":x.category,"image_url":x.image_url,"score":0.0} for x in rows]
        elif strategy=="category":
            category=request.query_params.get("category","")
            rows=Content.objects.filter(client=client,is_active=True,category__iexact=category).order_by("-created_at")[:top_k]
            name="category"; results=[{"content_id":x.content_id,"title":x.title,"category":x.category,"image_url":x.image_url,"score":0.0} for x in rows]
        else: return Response({"detail":"Unknown strategy."},status=400)
        return Response({"strategy":name,"count":len(results),"results":results})

import csv
import json
from io import TextIOWrapper
from rest_framework.parsers import MultiPartParser, FormParser

class DashboardCSVImportView(DashboardBase):
    parser_classes = [MultiPartParser, FormParser]
    def post(self, request, app_id):
        client=self.client(request,app_id)
        if not self.can_edit(request,client): return Response({"detail":"Developer or Admin role required."},status=403)
        upload=request.FILES.get("file")
        if not upload: return Response({"detail":"CSV file field is required."},status=400)
        if upload.size > 5*1024*1024: return Response({"detail":"Maximum CSV size is 5 MB."},status=400)
        try:
            wrapper=TextIOWrapper(upload.file,encoding="utf-8-sig",newline="")
            reader=csv.DictReader(wrapper)
            required={"content_id","title"}
            if not required.issubset(set(reader.fieldnames or [])):
                return Response({"detail":"CSV must include content_id and title columns."},status=400)
            schema=client.schemas.filter(is_active=True).first()
            objects=[]; errors=[]; seen=set()
            for row_number,row in enumerate(reader,start=2):
                if row_number>5002:
                    errors.append({"row":row_number,"error":"Maximum 5000 data rows exceeded."}); break
                try:
                    raw_meta=row.get("metadata") or "{}"
                    metadata=json.loads(raw_meta)
                    if not isinstance(metadata,dict): raise ValueError("metadata must be a JSON object")
                    data={"content_id":row.get("content_id",""),"title":row.get("title",""),"category":row.get("category", ""),"description":row.get("description", ""),"image_url":row.get("image_url", ""),"metadata":metadata}
                    if data["content_id"] in seen: raise ValueError("duplicate content_id in CSV")
                    seen.add(data["content_id"])
                    serializer=DashboardContentSerializer(data=data,context={"client":client}); serializer.is_valid(raise_exception=True)
                    objects.append(Content(client=client,schema_version=schema.version if schema else 1,**serializer.validated_data))
                except Exception as exc:
                    detail=getattr(exc,"detail",str(exc))
                    errors.append({"row":row_number,"error":str(detail)})
            if errors:
                return Response({"created":0,"failed":len(errors),"errors":errors,"detail":"No records were imported because one or more rows failed validation."},status=400)
            Content.objects.bulk_create(objects)
            return Response({"created":len(objects),"failed":0,"errors":[]},status=201)
        except UnicodeDecodeError:
            return Response({"detail":"CSV must be UTF-8 encoded."},status=400)
