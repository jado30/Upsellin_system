from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from recommendation.domain.models import User
from recommendation.presentation.serializers.profile_serializers import UserProfileSerializer
from django.db.models import Q
from django.db.models import Count
from rest_framework.permissions import IsAdminUser
from rest_framework.pagination import PageNumberPagination

class UserListView(APIView):
    permission_classes = [IsAdminUser]
    def get(self, request):
        gender = request.query_params.get("gender")
        line_type = request.query_params.get("line_type")
        location = request.query_params.get("location")
        age_range = request.query_params.get("age_range")

        filters = Q()

        if gender:
            filters &= Q(gender__iexact=gender)
        if line_type:
            filters &= Q(line_type__iexact=line_type)
        if location:
            filters &= Q(location__icontains=location)
        if age_range:
            filters &= Q(age_range=age_range)
        users = User.objects.filter(filters).order_by('id')
        paginator = PageNumberPagination()
        paginator.page_size = int(request.query_params.get("page_size", 10))  
        result_page = paginator.paginate_queryset(users, request)

        serializer = UserProfileSerializer(result_page, many=True)
        return paginator.get_paginated_response(serializer.data)
    
class UserDistributionByAgeRange(APIView):
    permission_classes = [IsAdminUser]
    def get(self, request):
        age_data = (
            User.objects.values('age_range')
            .annotate(user_count=Count('id'))
            .order_by('age_range')
        )
        return Response(age_data, status=status.HTTP_200_OK)
    
class UserDistributionByLocation(APIView):
    permission_classes = [IsAdminUser]
    def get(self, request):
        location_data = (
            User.objects.values('location')
            .annotate(user_count=Count('id'))
            .order_by('-user_count')
        )
        return Response(location_data, status=status.HTTP_200_OK)
