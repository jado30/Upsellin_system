from rest_framework import serializers
from recommendation.domain.models import FeedbackLog

class FeedbackLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = FeedbackLog
        fields = [
            'id', 'user', 'suggested_package', 'actual_usage_internet',
            'actual_usage_calls', 'actual_usage_sms', 'feedback_date',
            'prediction', 'accepted'
        ]
        read_only_fields = ['user', 'feedback_date', 'prediction']
