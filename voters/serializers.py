from rest_framework import serializers
from .models import Candidate, Voter, Vote

class VoterCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Voter
        fields = ("voter_id", "name", "age", "has_voted")
        read_only_fields = ("has_voted",)

    def validate_age(self, value):
        if value is not None and value < 18:
            raise serializers.ValidationError(f"invalid age: {value}, must be 18 or older")
        return value
class CandidateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Candidate
        fields = ("candidate_id", "name", "party")

class VoteCreateSerializer(serializers.Serializer):
    voter_id = serializers.IntegerField()
    candidate_id = serializers.IntegerField()

    def validate(self, attrs):
        # existence checks
        from .models import Voter, Candidate, Vote
        try:
            voter = Voter.objects.get(pk=attrs["voter_id"])
        except Voter.DoesNotExist:
            raise serializers.ValidationError({"message": f"Voter with id: {attrs['voter_id']} was not found"})
        try:
            candidate = Candidate.objects.get(pk=attrs["candidate_id"])
        except Candidate.DoesNotExist:
            raise serializers.ValidationError({"message": f"Candidate with id: {attrs['candidate_id']} was not found"})

        # duplicate voting check
        if Vote.objects.filter(voter=voter).exists():
            raise serializers.ValidationError({"message": f"Voter with id: {attrs['voter_id']} has already voted"})

        attrs["voter_obj"] = voter
        attrs["candidate_obj"] = candidate
        return attrs