from rest_framework import serializers
from .models import Voter

class VoterCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Voter
        fields = ("voter_id", "name", "age", "has_voted")
        read_only_fields = ("has_voted",)

    def validate_age(self, value):
        if value is not None and value < 18:
            raise serializers.ValidationError(f"invalid age: {value}, must be 18 or older")
        return value
