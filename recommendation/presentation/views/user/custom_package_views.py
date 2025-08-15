from django.utils.timezone import now
from django.db import transaction
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from recommendation.domain.models import User, CustomPackage, ActivatedPackage
from recommendation.presentation.serializers.custom_package_serializer import CustomPackageSerializer

def compute_price(internet_mb: float, calls_min: int, sms_count: float) -> float:
    return round(5 + (internet_mb * 0.03) + (calls_min * 0.15) + (sms_count * 0.05), 2)

class CustomPackageListCreateView(APIView):
  
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            profile = User.objects.get(auth_user=request.user)
        except User.DoesNotExist:
            return Response({"error": "User profile not found."}, status=404)

        qs = CustomPackage.objects.filter(user=profile).order_by('-customization_date', '-id')
        return Response(CustomPackageSerializer(qs, many=True).data, status=200)

    def post(self, request):
        try:
            profile = User.objects.get(auth_user=request.user)
        except User.DoesNotExist:
            return Response({"error": "User profile not found."}, status=404)

        serializer = CustomPackageSerializer(data=request.data)
        if serializer.is_valid():
            obj = serializer.save(user=profile, customization_date=now().date())
            return Response(CustomPackageSerializer(obj).data, status=201)
        return Response(serializer.errors, status=400)


class CustomPackageDetailView(APIView):
   
    permission_classes = [IsAuthenticated]

    def _get_obj(self, user, pk):
        try:
            return CustomPackage.objects.get(user=user, pk=pk)
        except CustomPackage.DoesNotExist:
            return None

    def get(self, request, pk):
        try:
            profile = User.objects.get(auth_user=request.user)
        except User.DoesNotExist:
            return Response({"error": "User profile not found."}, status=404)

        obj = self._get_obj(profile, pk)
        if not obj:
            return Response({"error": "Custom package not found."}, status=404)
        return Response(CustomPackageSerializer(obj).data, status=200)

    def put(self, request, pk):
        try:
            profile = User.objects.get(auth_user=request.user)
        except User.DoesNotExist:
            return Response({"error": "User profile not found."}, status=404)

        obj = self._get_obj(profile, pk)
        if not obj:
            return Response({"error": "Custom package not found."}, status=404)

        ser = CustomPackageSerializer(obj, data=request.data, partial=False)
        if ser.is_valid():
            ser.save()
            return Response(ser.data, status=200)
        return Response(ser.errors, status=400)

    def patch(self, request, pk):
        try:
            profile = User.objects.get(auth_user=request.user)
        except User.DoesNotExist:
            return Response({"error": "User profile not found."}, status=404)

        obj = self._get_obj(profile, pk)
        if not obj:
            return Response({"error": "Custom package not found."}, status=404)

        ser = CustomPackageSerializer(obj, data=request.data, partial=True)
        if ser.is_valid():
            ser.save()
            return Response(ser.data, status=200)
        return Response(ser.errors, status=400)

    def delete(self, request, pk):
        try:
            profile = User.objects.get(auth_user=request.user)
        except User.DoesNotExist:
            return Response({"error": "User profile not found."}, status=404)

        obj = self._get_obj(profile, pk)
        if not obj:
            return Response({"error": "Custom package not found."}, status=404)
        obj.delete()
        return Response(status=204)


class ActivateCustomPackageView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, pk):
        try:
            profile = User.objects.get(auth_user=request.user)
        except User.DoesNotExist:
            return Response({"error": "User profile not found."}, status=404)

        try:
            custom = CustomPackage.objects.get(user=profile, pk=pk)
        except CustomPackage.DoesNotExist:
            return Response({"error": "Custom package not found."}, status=404)

        today = now().date()

        if ActivatedPackage.objects.filter(
            user=profile,
            activation_date__year=today.year,
            activation_date__month=today.month
        ).exists():
            return Response({"error": "You already activated a package this month."}, status=400)

        computed_price = compute_price(custom.internet, custom.calls, custom.sms)

        ActivatedPackage.objects.create(
            user=profile,
            suggested_package=None,     
            package_name="Custom plan",
            internet_limit=custom.internet,
            call_limit=custom.calls,
            sms_limit=custom.sms,
            price=computed_price,      
            source='MANUAL',
            activation_date=today
        )
        return Response({"message": "Custom package activated."}, status=201)
