
from rest_framework import serializers
from recommendation.domain.models import SuggestedPackage

class SuggestedPackageSerializer(serializers.ModelSerializer):
    class Meta:
        model = SuggestedPackage
        fields = [
            'Final_internet', 'Final_calls', 'Final_sms',
            'Final_price', 'Final_date', 'source_type'
        ]
