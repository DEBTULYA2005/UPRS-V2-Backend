from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from django.db import transaction
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Content
from .serializers import ContentSerializer


class ContentListCreateView(generics.ListCreateAPIView):
    serializer_class = ContentSerializer

    def get_queryset(self):
        qs = Content.objects.filter(client=self.request.auth)
        category = self.request.query_params.get("category")
        search = self.request.query_params.get("q")
        if self.request.query_params.get("include_inactive", "").lower() not in {"1", "true"}:
            qs = qs.filter(is_active=True)
        if category:
            qs = qs.filter(category__iexact=category)
        if search:
            qs = qs.filter(title__icontains=search)
        return qs

    @extend_schema(
        summary="List your content (paginated)",
        parameters=[
            OpenApiParameter("category", str, description="Exact category (case-insensitive)"),
            OpenApiParameter("q", str, description="Title contains"),
            OpenApiParameter("include_inactive", bool, description="Include inactive content"),
        ],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(summary="Create a content item for your account")
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)

    def perform_create(self, serializer):
        schema = self.request.auth.schemas.filter(is_active=True).first()
        serializer.save(client=self.request.auth, schema_version=schema.version if schema else 1)


class ContentDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ContentSerializer

    def get_object(self):
        # Scoped to the authenticated client: other clients' IDs give 404.
        return get_object_or_404(
            Content, client=self.request.auth, content_id=self.kwargs["content_id"]
        )

    @extend_schema(summary="Retrieve, update or deactivate one content item by your content_id")
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def perform_update(self, serializer):
        schema = self.request.auth.schemas.filter(is_active=True).first()
        serializer.save(schema_version=schema.version if schema else serializer.instance.schema_version)

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=["is_active"])

class ContentBulkCreateView(APIView):
    def post(self, request):
        items=request.data.get("items") if isinstance(request.data,dict) else None
        if not isinstance(items,list) or not items or len(items)>500:
            return Response({"detail":"Provide an items array containing 1 to 500 records."},status=400)
        ids=[item.get("content_id") for item in items if isinstance(item,dict)]
        if len(ids)!=len(items) or len(ids)!=len(set(ids)):
            return Response({"detail":"Every item must be an object with a unique content_id in this batch."},status=400)
        serializer=ContentSerializer(data=items,many=True,context={"request":request})
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            schema=request.auth.schemas.filter(is_active=True).first()
            objects=[Content(client=request.auth,schema_version=schema.version if schema else 1,**row) for row in serializer.validated_data]
            Content.objects.bulk_create(objects)
        return Response({"created":len(objects),"items":ContentSerializer(objects,many=True).data},status=201)
