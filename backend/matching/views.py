from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.response import Response

from matching.models import OutboxMessage, StudentProposal
from matching.services.student_proposal import StudentProposalService


@api_view(["POST", "PATCH"])
@authentication_classes([])
@permission_classes([])
def review_student(request, current):
    student_proposal: StudentProposal | None = StudentProposalService.get_by_uuid(current)

    if not student_proposal:
        return Response({"error": "Student proposal not found"}, 400)

    if request.method == "POST":
        response = request.data.get("response")

        if not response:
            return Response({"error": "Missing response"}, 400)

        if response not in {StudentProposal.ACCEPT, StudentProposal.REJECT}:
            return Response({"error": "Unsupported response"}, 400)

        if "value" in student_proposal.response:
            return Response({"error": "Response already recorded"}, 400)

        StudentProposalService.update_response(student_proposal, response)
        return Response({"message": "Response recorded", "success": True})

    if request.method == "PATCH":
        response_value = student_proposal.response.get("value")
        submitted_fields = set(request.data.keys())

        if response_value is None:
            return Response({"error": "Response has not been recorded"}, 400)

        if response_value == StudentProposal.ACCEPT:
            unexpected_fields = submitted_fields - {"match_rating"}

            if unexpected_fields:
                return Response(
                    {"error": "Only match_rating is allowed for an accepted proposal"},
                    400,
                )

            match_rating = request.data.get("match_rating")

            if match_rating is None:
                return Response({"error": "Missing match rating"}, 400)

            if "match_rating" in student_proposal.response:
                return Response({"error": "Match rating already recorded"}, 400)

            StudentProposalService.update_match_rating(student_proposal, match_rating)
            return Response({"message": "Match rating recorded", "success": True})

        if response_value == StudentProposal.REJECT:
            unexpected_fields = submitted_fields - {"reason"}

            if unexpected_fields:
                return Response(
                    {"error": "Only reason is allowed for a rejected proposal"},
                    400,
                )

            reason = request.data.get("reason")

            if reason is None:
                return Response({"error": "Missing reason"}, 400)

            if "reason" in student_proposal.response:
                return Response({"error": "Reason already recorded"}, 400)

            StudentProposalService.update_reason(student_proposal, reason)
            return Response({"message": "Reason recorded", "success": True})

        return Response({"error": "Unsupported stored response"}, 400)

    return Response(data={"message": "Method Not Allowed"}, status=status.HTTP_405_METHOD_NOT_ALLOWED)


@api_view(["GET"])
@authentication_classes([])
@permission_classes([])
def get_proposal_active(request, student_proposal_uuid):
    student_proposal = StudentProposalService.get_by_uuid(student_proposal_uuid)

    if not student_proposal:
        return Response({"error": "Student proposal not found"}, status=status.HTTP_404_NOT_FOUND)

    mentor_request = student_proposal.mentor_request

    return Response(
        {
            "is_matched": mentor_request.is_closed_for_proposals,
            "student_name": mentor_request.student_name,
            "response_value": student_proposal.response.get("value"),
        }
    )


@api_view(["GET"])
@authentication_classes([])
@permission_classes([])
def list_proposals(request):
    proposals = StudentProposal.objects.select_related("mentor", "mentor_request").order_by("-created_at")
    return Response(
        [
            {
                "uuid": str(proposal.uuid),
                "mentor_name": proposal.mentor.name,
                "student_name": proposal.mentor_request.student_name,
                "response": proposal.response,
                "yes_url": proposal.yes_url,
                "no_url": proposal.no_url,
            }
            for proposal in proposals
        ]
    )


@api_view(["GET"])
@authentication_classes([])
@permission_classes([])
def list_outbox(request):
    messages = OutboxMessage.objects.order_by("-created_at")
    return Response(
        [
            {
                "id": message.id,
                "subject": message.subject,
                "recipient": message.recipient,
                "body": message.body,
                "created_at": message.created_at.isoformat(),
            }
            for message in messages
        ]
    )
