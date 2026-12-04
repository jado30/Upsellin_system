from django.db import IntegrityError, transaction
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAdminUser

from recommendation.domain.models import ClusterPackage
from recommendation.presentation.serializers.clustermodel_serializer import ClusterPackageSerializer

class ClusterPackageListView(APIView):
    
    permission_classes = [IsAdminUser]

    def get(self, request):
        qs = ClusterPackage.objects.all().order_by('cluster_id')
        data = ClusterPackageSerializer(qs, many=True).data
        return Response(data, status=status.HTTP_200_OK)


class ClusterPackageCreateView(APIView):
   
    permission_classes = [IsAdminUser]

    @transaction.atomic
    def post(self, request, cluster_id: int):
        payload = request.data.copy()
        payload['cluster_id'] = cluster_id
        ser = ClusterPackageSerializer(data=payload)
        if not ser.is_valid():
            return Response(ser.errors, status=status.HTTP_400_BAD_REQUEST)
        try:
            obj = ser.save()
            return Response(ClusterPackageSerializer(obj).data, status=status.HTTP_201_CREATED)
        except IntegrityError:
            return Response(
                {"error": "This cluster already has a package. Use PUT/PATCH to update instead."},
                status=status.HTTP_409_CONFLICT
            )


class ClusterPackageRetrieveUpdateDeleteView(APIView):
    permission_classes = [IsAdminUser]

    def _get(self, cluster_id: int):
        return ClusterPackage.objects.filter(cluster_id=cluster_id).first()

    def get(self, request, cluster_id: int):
        obj = self._get(cluster_id)
        if not obj:
            return Response({"error": "Package not found for this cluster."}, status=status.HTTP_404_NOT_FOUND)
        return Response(ClusterPackageSerializer(obj).data, status=status.HTTP_200_OK)

    @transaction.atomic
    def put(self, request, cluster_id: int):
        obj = self._get(cluster_id)
        if not obj:
            return Response({"error": "Package not found for this cluster."}, status=status.HTTP_404_NOT_FOUND)

        payload = request.data.copy()
        payload['cluster_id'] = cluster_id 
        ser = ClusterPackageSerializer(obj, data=payload, partial=False)
        if ser.is_valid():
            updated = ser.save()
            return Response(ClusterPackageSerializer(updated).data, status=status.HTTP_200_OK)
        return Response(ser.errors, status=status.HTTP_400_BAD_REQUEST)

    @transaction.atomic
    def patch(self, request, cluster_id: int):
        obj = self._get(cluster_id)
        if not obj:
            return Response({"error": "Package not found for this cluster."}, status=status.HTTP_404_NOT_FOUND)

        ser = ClusterPackageSerializer(obj, data=request.data, partial=True)
        if ser.is_valid():
            updated = ser.save()
            return Response(ClusterPackageSerializer(updated).data, status=status.HTTP_200_OK)
        return Response(ser.errors, status=status.HTTP_400_BAD_REQUEST)

    @transaction.atomic
    def delete(self, request, cluster_id: int):
        obj = self._get(cluster_id)
        if not obj:
            return Response({"error": "Package not found for this cluster."}, status=status.HTTP_404_NOT_FOUND)
        obj.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
