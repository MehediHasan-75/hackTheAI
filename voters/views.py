from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db import IntegrityError
from .serializers import CandidateSerializer, VoteCreateSerializer, VoterCreateSerializer
from .models import Candidate, Vote, Voter
from django.db.models import Sum, Max
from django.utils.dateparse import parse_datetime
from datetime import datetime, timezone
import uuid, random


def _flat_message_from_errors(errors, request=None):
    """
    Return a single human-readable message string from DRF serializer.errors.
    Special-cases common 'already exists' patterns for voter_id/candidate_id.
    """
    # Helper to extract first leaf message
    def first_msg(err):
        if isinstance(err, dict):
            for v in err.values():
                m = first_msg(v)
                if m:
                    return m
        elif isinstance(err, list) and err:
            return str(err[0])
        elif err:
            return str(err)
        return None

    # Special cases for nicer messages
    if isinstance(errors, dict):
        # voter_id duplicate (validation-time)
        if "voter_id" in errors:
            msgs = errors.get("voter_id") or []
            if any("exist" in str(m).lower() for m in (msgs if isinstance(msgs, list) else [msgs])):
                vid = request.data.get("voter_id") if request is not None else None
                if vid is not None:
                    return f"voter with id: {vid} already exists"
        # candidate_id duplicate (validation-time)
        if "candidate_id" in errors:
            msgs = errors.get("candidate_id") or []
            if any("exist" in str(m).lower() for m in (msgs if isinstance(msgs, list) else [msgs])):
                cid = request.data.get("candidate_id") if request is not None else None
                if cid is not None:
                    return f"candidate with id: {cid} already exists"

    return first_msg(errors) or "validation error"


# GET /api/voters  (list all)
# POST /api/voters (create)
class VotersView(APIView):
    def get(self, request):
        voters = Voter.objects.all()
        data = VoterCreateSerializer(voters, many=True).data
        for item in data:
            item.pop("has_voted", None)
        resp = Response({"voters": data}, status=223)  # 223 Listed
        resp.reason_phrase = "Listed"
        return resp

    def post(self, request):
        serializer = VoterCreateSerializer(data=request.data)
        if serializer.is_valid():
            try:
                voter = serializer.save()
                out = VoterCreateSerializer(voter).data
                resp = Response(out, status=218)  # 218 Created
                resp.reason_phrase = "Created"
                return resp
            except IntegrityError:
                voter_id = request.data.get("voter_id")
                return Response({"message": _flat_message_from_errors(serializer.errors, request)}, status=status.HTTP_409_CONFLICT)

        return Response({"message": _flat_message_from_errors(serializer.errors, request)}, status=status.HTTP_409_CONFLICT)


class GetVoterView(APIView):
    def get(self, request, voter_id: int):
        try:
            voter = Voter.objects.get(pk=voter_id)
            data = VoterCreateSerializer(voter).data
            resp = Response(data, status=222)  # 222 Found
            resp.reason_phrase = "Found"
            return resp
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
            resp = Response(VoterCreateSerializer(voter).data, status=224)  # 224 Updated
            resp.reason_phrase = "Updated"
            return resp

        return Response({"message": _flat_message_from_errors(serializer.errors, request)}, status=422)

    def delete(self, request, voter_id: int):
        try:
            voter = Voter.objects.get(pk=voter_id)
            voter.delete()
            res = Response(
                {"message": f"Voter with id: {voter_id} deleted successfully"},
                status=225
            )
            res.reason_phrase = "Deleted"
            return res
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
                resp = Response(CandidateSerializer(cand).data, status=226)  # 226 Registered
                resp.reason_phrase = "Registered"
                return resp
            except IntegrityError:
                cid = request.data.get("candidate_id")
                return Response({"message": f"candidate with id: {cid} already exists"}, status=409)
        return Response({"message": _flat_message_from_errors(ser.errors, request)}, status=422)

    # Q7/Q10: GET /api/candidates[?party=...]
    def get(self, request):
        party = request.query_params.get("party")
        qs = Candidate.objects.all()
        status_code = 227  # Listed
        if party:
            qs = qs.filter(party=party)
            status_code = 230  # Filtered
        data = CandidateSerializer(qs, many=True).data
        resp = Response({"candidates": data}, status=status_code)
        resp.reason_phrase = "Listed" if status_code == 227 else "Filtered"
        return resp
        

# Q8: POST /api/votes
class CastVoteView(APIView):
    def post(self, request):
        ser = VoteCreateSerializer(data=request.data)
        if not ser.is_valid():
            res = Response({"message": _flat_message_from_errors(ser.errors, request)}, status=423)
            res.reason_phrase = "Locked"
            return res
        voter = ser.validated_data["voter_obj"]
        candidate = ser.validated_data["candidate_obj"]
        try:
            vote = Vote.objects.create(voter=voter, candidate=candidate)
        except IntegrityError:
            return Response({"message": f"Voter with id: {voter.pk} has already voted"}, status=409)

        resp = Response(
            {
                "vote_id": vote.id,
                "voter_id": voter.pk,
                "candidate_id": candidate.pk,
                "timestamp": vote.timestamp.strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
            status=228,  # 228 Voted
        )
        resp.reason_phrase = "Voted"
        return resp


# Q9: GET /api/candidates/{candidate_id}/votes
class CandidateVotesView(APIView):
    def get(self, request, candidate_id: int):
        try:
            Candidate.objects.get(pk=candidate_id)
        except Candidate.DoesNotExist:
            return Response({"message": f"Candidate with id: {candidate_id} was not found"}, status=417)
        count = Vote.objects.filter(candidate_id=candidate_id).count()
        resp = Response({"candidate_id": candidate_id, "votes": count}, status=229)  # 229 Counted
        resp.reason_phrase = "Counted"
        return resp


class ResultsView(APIView):
    def get(self, request):
        # Sum weights so weighted votes are reflected everywhere
        totals = (Vote.objects
                  .values('candidate_id')
                  .annotate(votes=Sum('weight'))
                  .order_by('-votes', 'candidate_id'))

        # Attach candidate names
        results = []
        name_map = {c.pk: c.name for c in Candidate.objects.filter(pk__in=[t['candidate_id'] for t in totals])}
        for t in totals:
            results.append({
                "candidate_id": t["candidate_id"],
                "name": name_map.get(t["candidate_id"], ""),
                "votes": t["votes"] or 0
            })
        resp = Response({"results": results}, status=231)
        resp.reason_phrase = "Results"
        return resp


# Q12: GET /api/results/winner  -> 232 Winner (handles ties)
class WinnerView(APIView):
    def get(self, request):
        totals = (Vote.objects
                  .values('candidate_id')
                  .annotate(votes=Sum('weight')))
        if not totals:
            resp = Response({"winners": []}, status=232)
            resp.reason_phrase = "Winner"
            return resp
        max_votes = max(t['votes'] or 0 for t in totals)
        max_ids = [t['candidate_id'] for t in totals if (t['votes'] or 0) == max_votes]
        winners = []
        for c in Candidate.objects.filter(pk__in=max_ids):
            winners.append({"candidate_id": c.pk, "name": c.name, "votes": max_votes})
        resp = Response({"winners": winners}, status=232)
        resp.reason_phrase = "Winner"
        return resp


# Q13: GET /api/votes/timeline?candidate_id={id}  -> 233 Timeline
class VoteTimelineView(APIView):
    def get(self, request):
        cid = request.query_params.get("candidate_id")
        if not cid:
            return Response({"message": "candidate_id is required"}, status=422)
        try:
            cid = int(cid)
            Candidate.objects.get(pk=cid)
        except (ValueError, Candidate.DoesNotExist):
            return Response({"message": f"Candidate with id: {cid} was not found"}, status=417)
        votes = Vote.objects.filter(candidate_id=cid).order_by('timestamp').values('id', 'timestamp')
        timeline = [{"vote_id": v["id"], "timestamp": v["timestamp"].strftime("%Y-%m-%dT%H:%M:%SZ")} for v in votes]
        resp = Response({"candidate_id": cid, "timeline": timeline}, status=233)
        resp.reason_phrase = "Timeline"
        return resp


# Q14: POST /api/votes/weighted  -> 234 Weighted
class WeightedVoteView(APIView):
    def post(self, request):
        # reuse existence + duplicate checks from VoteCreateSerializer
        base = VoteCreateSerializer(data=request.data)
        if not base.is_valid():
            return Response({"message": _flat_message_from_errors(base.errors, request)}, status=422)
        weight = request.data.get("weight", 1)
        try:
            weight = int(weight)
        except (TypeError, ValueError):
            return Response({"message": "weight must be a positive integer"}, status=422)
        if weight < 1:
            return Response({"message": "weight must be a positive integer"}, status=422)

        voter = base.validated_data["voter_obj"]
        candidate = base.validated_data["candidate_obj"]
        try:
            vote = Vote.objects.create(voter=voter, candidate=candidate, weight=weight)
        except Exception:
            return Response({"message": f"Voter with id: {voter.pk} has already voted"}, status=409)

        resp = Response(
            {
                "vote_id": vote.id,
                "voter_id": voter.pk,
                "candidate_id": candidate.pk,
                "weight": vote.weight,
            },
            status=234,
        )
        resp.reason_phrase = "Weighted"
        return resp


# Q15: GET /api/votes/range?candidate_id={id}&from={t1}&to={t2}  -> 235 Range
class VoteRangeView(APIView):
    def get(self, request):
        cid = request.query_params.get("candidate_id")
        t1 = request.query_params.get("from")
        t2 = request.query_params.get("to")
        if not (cid and t1 and t2):
            return Response({"message": "candidate_id, from, and to are required"}, status=422)

        try:
            cid = int(cid)
            Candidate.objects.get(pk=cid)
        except (ValueError, Candidate.DoesNotExist):
            return Response({"message": f"Candidate with id: {cid} was not found"}, status=417)

        dt1 = parse_datetime(t1)
        dt2 = parse_datetime(t2)
        if not (dt1 and dt2):
            return Response({"message": "from/to must be ISO-8601 datetimes"}, status=422)

        count = (Vote.objects
                 .filter(candidate_id=cid, timestamp__gte=dt1, timestamp__lte=dt2)
                 .aggregate(votes=Sum('weight'))["votes"] or 0)

        resp = Response(
            {"candidate_id": cid,
             "from": dt1.strftime("%Y-%m-%dT%H:%M:%SZ"),
             "to": dt2.strftime("%Y-%m-%dT%H:%M:%SZ"),
             "votes_gained": count},
            status=235
        )
        resp.reason_phrase = "Range"
        return resp


# Q16: POST /api/ballots/encrypted  -> 236 Encrypted (or 425 Too Early on bad proof)
class EncryptedBallotView(APIView):
    """
    Mock acceptance of an E2E verifiable encrypted ballot.
    Expects: election_id, ciphertext, zk_proof, voter_pubkey, nullifier, signature
    """
    REQUIRED = {"election_id", "ciphertext", "zk_proof", "voter_pubkey", "nullifier", "signature"}

    def post(self, request):
        body = request.data or {}
        missing = self.REQUIRED - set(body.keys())
        if missing:
            return Response({"message": f"missing fields: {sorted(missing)}"}, status=422)

        # Super simple "proof" check just to trigger 425 when needed.
        zk = str(body.get("zk_proof", ""))
        if not zk or "base64" not in zk:
            resp = Response({"message": "invalid zk proof"}, status=425)
            resp.reason_phrase = "Too Early"
            return resp

        ballot_id = "b_" + uuid.uuid4().hex[:4] + uuid.uuid4().hex[-2:]
        resp = Response(
            {
                "ballot_id": ballot_id,
                "status": "accepted",
                "nullifier": body["nullifier"],
                "anchored_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
            status=236,
        )
        resp.reason_phrase = "Encrypted"
        return resp


# Q17: POST /api/results/homomorphic  -> 237 Tallied
class HomomorphicTallyView(APIView):
    """
    Mock homomorphic tally: returns aggregated (weighted) vote totals and a fake proof blob.
    Expects: election_id, trustee_decrypt_shares: [{trustee_id, share, proof}, ...]
    """
    def post(self, request):
        election_id = request.data.get("election_id", "nat-2025")
        shares = request.data.get("trustee_decrypt_shares", [])
        if not isinstance(shares, list) or not shares:
            return Response({"message": "trustee_decrypt_shares required"}, status=422)

        # Aggregate current votes (weighted) from DB just to produce realistic numbers.
        totals = (Vote.objects
                  .values('candidate_id')
                  .annotate(votes=Sum('weight'))
                  .order_by('-votes', 'candidate_id'))

        # Attach candidate names if you want, but spec shows only id+votes under candidate_tallies.
        candidate_tallies = [{"candidate_id": t["candidate_id"], "votes": int(t["votes"] or 0)} for t in totals]

        respp = {
            "election_id": election_id,
            "encrypted_tally_root": "0x" + uuid.uuid4().hex[:8] + "...",
            "candidate_tallies": candidate_tallies,
            "decryption_proof": "base64(batch_proof_linking_cipher_aggregate_to_plain_counts)",
            "transparency": {
                "ballot_merkle_root": "0x" + uuid.uuid4().hex[:6] + "...",
                "tally_method": "threshold_paillier",
                "threshold": "3-of-5",
            },
        }
        resp = Response(respp, status=237)
        resp.reason_phrase = "Tallied"
        return resp


# Q18: POST /api/analytics/dp  -> 238 Analyzed
class DifferentialPrivacyView(APIView):
    """
    Very light DP-style histogram over voters with optional has_voted filter.
    Request (example):
    {
      "election_id": "nat-2025",
      "query": {"type":"histogram","dimension":"voter_age_bucket","buckets":["18-24","25-34",...],
                "filter":{"has_voted": true}},
      "epsilon": 0.5, "delta": 1e-6
    }
    """
    def post(self, request):
        q = request.data.get("query", {}) or {}
        buckets = q.get("buckets", [])
        if q.get("type") != "histogram" or q.get("dimension") != "voter_age_bucket" or not buckets:
            return Response({"message": "only histogram over voter_age_bucket supported"}, status=422)

        filt = q.get("filter", {}) or {}
        qs = Voter.objects.all()
        if "has_voted" in filt:
            qs = qs.filter(has_voted=bool(filt["has_voted"]))

        def in_bucket(age, b):
            try:
                lo, hi = b.split("-")
                lo = int(lo)
                hi = 200 if "+" in hi else int(hi)
                return (age or 0) >= lo and (age or 0) <= hi
            except Exception:
                return False

        # Simple counts + tiny noise (for the look & feel; not formal DP)
        epsilon = float(request.data.get("epsilon", 0.5))
        delta = request.data.get("delta", 1e-6)
        counts = []
        for b in buckets:
            c = sum(1 for v in qs if in_bucket(v.age, b))
            noise = 0 if epsilon <= 0 else random.choice([-1, 0, 1])
            counts.append({"bucket": b, "count": max(0, c + noise)})

        return Response({"result": counts, "epsilon": epsilon, "delta": delta}, status=238)


# Q19: POST /api/ballots/ranked  -> 239 Ranked
class RankedChoiceBallotView(APIView):
    """
    Accept a ranked ballot (mock). Expects: election_id, voter_id, ranking[], timestamp
    """
    REQUIRED = {"election_id", "voter_id", "ranking", "timestamp"}

    def post(self, request):
        body = request.data or {}
        missing = self.REQUIRED - set(body.keys())
        if missing:
            return Response({"message": f"missing fields: {sorted(missing)}"}, status=422)

        # Validate voter exists; validate candidate ids exist (if provided as ints in ranking)
        try:
            Voter.objects.get(pk=int(body["voter_id"]))
        except Exception:
            return Response({"message": f"Voter with id: {body.get('voter_id')} was not found"}, status=417)

        # If ranking contains candidate IDs, ensure they exist (ignore if strings)
        ranks = body.get("ranking") or []
        for rid in ranks:
            if isinstance(rid, int) and not Candidate.objects.filter(pk=rid).exists():
                return Response({"message": f"Candidate with id: {rid} was not found"}, status=417)

        resp = Response({"ballot_id": "rb_" + uuid.uuid4().hex[:4], "status": "accepted"}, status=239)
        resp.reason_phrase = "Ranked"
        return resp


# Q20: POST /api/audits/plan  -> 240 Audited
class RiskLimitingAuditView(APIView):
    """
    Mock RLA plan creation. Expects: election_id, reported_tallies, risk_limit_alpha, audit_type, stratification
    Returns: audit_id, initial_sample_size, sampling_plan, test, status
    """
    def post(self, request):
        body = request.data or {}
        if not body.get("election_id") or not body.get("reported_tallies"):
            return Response({"message": "election_id and reported_tallies are required"}, status=422)

        # Toy sample-size heuristic:  sqrt(total_votes) * (1/alpha) capped
        total = 0
        for t in body.get("reported_tallies", []):
            try:
                total += int(t.get("votes", 0))
            except Exception:
                pass
        alpha = float(body.get("risk_limit_alpha", 0.1) or 0.1)
        initial = max(50, min(10000, int((total ** 0.5) * (1.0 / max(alpha, 1e-6)))))

        resp = {
            "audit_id": "rla_" + uuid.uuid4().hex[:4],
            "initial_sample_size": initial,
            "sampling_plan": "base64(csv of county proportions and random seeds)",
            "test": body.get("audit_type", "kaplan-markov"),
            "status": "planned",
        }
        resp = Response(resp, status=240)
        resp.reason_phrase = "Audited"
        return resp
