from django.test import TestCase
from rest_framework.test import APIClient

from matching.models import Mentor, MentorRequest, StudentProposal
from matching.services.student_proposal import StudentProposalService


class ReviewStudentPostTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.mentor = Mentor.objects.create(name="Alex", email="alex@example.com")
        self.mentor_request = MentorRequest.objects.create(student_name="Jamie")
        self.proposal = StudentProposal.objects.create(mentor=self.mentor, mentor_request=self.mentor_request)

    def test_records_accept_response(self):
        response = self.client.post(
            f"/api/review-student/{self.proposal.uuid}/",
            {"response": StudentProposal.ACCEPT},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.response["value"], StudentProposal.ACCEPT)

    def test_records_reject_response(self):
        response = self.client.post(
            f"/api/review-student/{self.proposal.uuid}/",
            {"response": StudentProposal.REJECT},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.response["value"], StudentProposal.REJECT)

    def test_rejects_second_response(self):
        StudentProposalService.update_response(self.proposal, StudentProposal.ACCEPT)

        response = self.client.post(
            f"/api/review-student/{self.proposal.uuid}/",
            {"response": StudentProposal.REJECT},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["error"], "Response already recorded")


class ReviewStudentPatchTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.mentor = Mentor.objects.create(name="Alex", email="alex@example.com")
        self.mentor_request = MentorRequest.objects.create(student_name="Jamie")
        self.proposal = StudentProposal.objects.create(mentor=self.mentor, mentor_request=self.mentor_request)
        StudentProposalService.update_response(self.proposal, StudentProposal.REJECT)

    def test_rejects_match_rating_for_rejected_proposal(self):
        response = self.client.patch(
            f"/api/review-student/{self.proposal.uuid}/",
            {"reason": {"no_good_fit": True}, "match_rating": 3},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["error"], "Only reason is allowed for a rejected proposal")
        self.proposal.refresh_from_db()
        self.assertNotIn("reason", self.proposal.response)
        self.assertNotIn("match_rating", self.proposal.response)

    def test_records_decline_reason(self):
        response = self.client.patch(
            f"/api/review-student/{self.proposal.uuid}/",
            {"reason": {"no_good_fit": True}},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.response["reason"], {"no_good_fit": True})
        self.assertNotIn("match_rating", self.proposal.response)

    def test_records_match_rating(self):
        StudentProposalService.update_response(self.proposal, StudentProposal.ACCEPT)

        response = self.client.patch(
            f"/api/review-student/{self.proposal.uuid}/",
            {"match_rating": 8},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.response["match_rating"], 8)
        self.assertNotIn("reason", self.proposal.response)

    def test_rejects_reason_for_accepted_proposal(self):
        StudentProposalService.update_response(self.proposal, StudentProposal.ACCEPT)

        response = self.client.patch(
            f"/api/review-student/{self.proposal.uuid}/",
            {"match_rating": 8, "reason": {"no_good_fit": True}},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["error"], "Only match_rating is allowed for an accepted proposal")
        self.proposal.refresh_from_db()
        self.assertNotIn("match_rating", self.proposal.response)
        self.assertNotIn("reason", self.proposal.response)

    def test_rejects_match_rating_only_for_rejected_proposal(self):
        response = self.client.patch(
            f"/api/review-student/{self.proposal.uuid}/",
            {"match_rating": 3},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["error"], "Only reason is allowed for a rejected proposal")
        self.proposal.refresh_from_db()
        self.assertNotIn("match_rating", self.proposal.response)

    def test_rejects_reason_only_for_accepted_proposal(self):
        StudentProposalService.update_response(self.proposal, StudentProposal.ACCEPT)

        response = self.client.patch(
            f"/api/review-student/{self.proposal.uuid}/",
            {"reason": {"no_good_fit": True}},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["error"], "Only match_rating is allowed for an accepted proposal")
        self.proposal.refresh_from_db()
        self.assertNotIn("reason", self.proposal.response)

    def test_rejects_unknown_field(self):
        response = self.client.patch(
            f"/api/review-student/{self.proposal.uuid}/",
            {"unknown_field": "value"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["error"], "Only reason is allowed for a rejected proposal")
        self.proposal.refresh_from_db()
        self.assertNotIn("unknown_field", self.proposal.response)

    def test_rejects_second_reason(self):
        self.client.patch(
            f"/api/review-student/{self.proposal.uuid}/",
            {"reason": {"no_bandwidth": True}},
            format="json",
        )

        response = self.client.patch(
            f"/api/review-student/{self.proposal.uuid}/",
            {"reason": {"timezone_issue": True}},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["error"], "Reason already recorded")

    def test_rejects_second_match_rating(self):
        StudentProposalService.update_response(self.proposal, StudentProposal.ACCEPT)
        self.client.patch(
            f"/api/review-student/{self.proposal.uuid}/",
            {"match_rating": 8},
            format="json",
        )

        response = self.client.patch(
            f"/api/review-student/{self.proposal.uuid}/",
            {"match_rating": 6},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["error"], "Match rating already recorded")
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.response["match_rating"], 8)


class ProposalActiveTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.mentor = Mentor.objects.create(name="Alex", email="alex@example.com")
        self.mentor_request = MentorRequest.objects.create(student_name="Jamie")
        self.proposal = StudentProposal.objects.create(mentor=self.mentor, mentor_request=self.mentor_request)

    def test_returns_student_and_open_status(self):
        response = self.client.get(f"/api/proposal-active/{self.proposal.uuid}/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["student_name"], "Jamie")
        self.assertFalse(response.data["is_matched"])
        self.assertIsNone(response.data["response_value"])
