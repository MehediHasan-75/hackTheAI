from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db import IntegrityError
from .serializers import CandidateSerializer, VoteCreateSerializer, VoterCreateSerializer
from .models import Candidate, Vote, Voter


# GET /api/voters  (list all)
# POST /api/voters (create)
class VotersView(APIView):
    def get(self, request):
        voters = Voter.objects.all()
        data = VoterCreateSerializer(voters, many=True).data
        return Response({"voters": data}, status=223)  # 223 Listed

    def post(self, request):
        serializer = VoterCreateSerializer(data=request.data)
        if serializer.is_valid():
            try:
                voter = serializer.save()
                out = VoterCreateSerializer(voter).data
                return Response(out, status=218)  # 218 Created
            except IntegrityError:
                voter_id = request.data.get("voter_id")
                return Response(
                    {"message": f"voter with id: {voter_id} already exists"},
                    status=status.HTTP_409_CONFLICT,
                )
        return Response({"message": serializer.errors}, status=422)
class GetVoterView(APIView):
    def get(self, request, voter_id: int):
        try:
            voter = Voter.objects.get(pk=voter_id)
            data = VoterCreateSerializer(voter).data
            return Response(data, status=222)  # 222 Found
        except Voter.DoesNotExist:
            return Response({"message": f"Voter with id: {voter_id} was not found"}, status=417)

    def put(self, request, voter_id: int):
        try:
            voter = Voter.objects.get(pk=voter_id)
        except Voter.DoesNotExist:
            return Response({"message": f"Voter with id: {voter_id} was not found"}, status=417)

        serializer = VoterCreateSerializer(voter, data=request.data, partial=True)
        if serializer.is_valid():
            voter = serializer.save()
            return Response(VoterCreateSerializer(voter).data, status=224)  # 224 Updated

        # flatten to exact message format when it's only age error
        errs = serializer.errors
        if "age" in errs and errs["age"]:
            return Response({"message": errs["age"][0]}, status=422)
        return Response({"message": errs}, status=422)
    def delete(self, request, voter_id: int):
        try:
            voter = Voter.objects.get(pk=voter_id)
            voter.delete()
            return Response(
                {"message": f"Voter with id: {voter_id} deleted successfully"},
                status=225
            )
        except Voter.DoesNotExist:
            return Response(
                {"message": f"Voter with id: {voter_id} was not found"},
                status=417
            )
class CandidatesView(APIView):
    def post(self, request):
        ser = CandidateSerializer(data=request.data)
        if ser.is_valid():
            try:
                cand = ser.save()
                return Response(CandidateSerializer(cand).data, status=226)  # 226 Registered
            except IntegrityError:
                cid = request.data.get("candidate_id")
                return Response({"message": f"candidate with id: {cid} already exists"}, status=409)
        return Response({"message": ser.errors}, status=422)

    # Q7/Q10: GET /api/candidates[?party=...]
    def get(self, request):
        party = request.query_params.get("party")
        qs = Candidate.objects.all()
        status_code = 227  # Listed
        if party:
            qs = qs.filter(party=party)
            status_code = 230  # Filtered
        data = CandidateSerializer(qs, many=True).data
        return Response({"candidates": data}, status=status_code)
        
# Q8: POST /api/votes
class CastVoteView(APIView):
    def post(self, request):
        ser = VoteCreateSerializer(data=request.data)
        if not ser.is_valid():
            # message already shaped by serializer
            return Response(ser.errors, status=422)
        voter = ser.validated_data["voter_obj"]
        candidate = ser.validated_data["candidate_obj"]
        try:
            vote = Vote.objects.create(voter=voter, candidate=candidate)
        except IntegrityError:
            return Response({"message": f"Voter with id: {voter.pk} has already voted"}, status=409)

        return Response(
            {
                "vote_id": vote.id,
                "voter_id": voter.pk,
                "candidate_id": candidate.pk,
                "timestamp": vote.timestamp.strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
            status=228,  # 228 Voted
        )

# Q9: GET /api/candidates/{candidate_id}/votes
class CandidateVotesView(APIView):
    def get(self, request, candidate_id: int):
        try:
            Candidate.objects.get(pk=candidate_id)
        except Candidate.DoesNotExist:
            return Response({"message": f"Candidate with id: {candidate_id} was not found"}, status=417)
        count = Vote.objects.filter(candidate_id=candidate_id).count()
        return Response({"candidate_id": candidate_id, "votes": count}, status=229)  # 229 Counted
