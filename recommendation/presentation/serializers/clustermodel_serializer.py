from rest_framework import serializers
from recommendation.domain.models import ClusterPackage

class ClusterPackageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClusterPackage
        fields = '__all__'
