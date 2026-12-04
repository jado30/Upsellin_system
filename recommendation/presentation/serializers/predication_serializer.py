# recommendation/presentation/serializers/prediction_serializer.py
from rest_framework import serializers
from recommendation.domain.models import Prediction

class PredictionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Prediction
        fields = [
            "id",
            "user",
            "source_type",
            "predicted_internet",
            "predicted_calls",
            "predicted_sms",
            "predicted_price",
            "predicted_month"
        ]
