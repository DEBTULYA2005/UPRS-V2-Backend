from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import EventCreateSerializer, EventSerializer


class EventCreateView(APIView):
    @extend_schema(
        summary="Record a user interaction (view / search / like / save)",
        description="The weight is calculated by the server from event_type "
                    "(view=1, search=2, like=3, save=4). Any weight in the body is ignored.",
        request=EventCreateSerializer,
        responses={201: EventSerializer},
    )
    def post(self, request):
        serializer = EventCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        interaction = serializer.save()
        return Response(EventSerializer(interaction).data, status=status.HTTP_201_CREATED)


class EventBulkCreateView(APIView):
    def post(self, request):
        items=request.data.get("items") if isinstance(request.data,dict) else None
        if not isinstance(items,list) or not items or len(items)>500:
            return Response({"detail":"Provide an items array containing 1 to 500 events."},status=400)
        serializer=EventCreateSerializer(data=items,many=True,context={"request":request})
        serializer.is_valid(raise_exception=True)
        objects=serializer.save()
        return Response({"created":len(objects),"items":EventSerializer(objects,many=True).data},status=201)
