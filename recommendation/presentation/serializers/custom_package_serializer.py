from rest_framework import serializers
from recommendation.domain.models import CustomPackage

class CustomPackageSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomPackage
        # بدون price لأنك شلته من الموديل
        fields = ['id', 'suggested_package', 'internet', 'calls', 'sms', 'customization_date']
        read_only_fields = ['customization_date']

    def validate(self, attrs):
        for f in ['internet', 'calls', 'sms']:
            if f in attrs and attrs[f] is not None and float(attrs[f]) < 0:
                raise serializers.ValidationError({f: "Must be >= 0"})
        return attrs
