import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";

import * as api from "../api";
import { FeedbackForm } from "./MatchingFeedbackForm";

export function ReviewStudent() {
  const { uuid, decision } = useParams();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(false);
  const [responseRecorded, setResponseRecorded] = useState(false);
  const [isMatched, setIsMatched] = useState(false);
  const [studentName, setStudentName] = useState("The student");

  useEffect(() => {
    let cancelled = false;

    setLoading(true);
    setError(false);
    setResponseRecorded(false);

    if (!["accept", "reject"].includes(decision)) {
      setError(true);
      setLoading(false);
      return () => {
        cancelled = true;
      };
    }

    const loadProposal = async () => {
      try {
        const { data } = await api.getProposalActive(uuid);

        if (cancelled) return;

        setIsMatched(data.is_matched);
        setStudentName(data.student_name);

        let storedResponse = data.response_value;

        if (!storedResponse) {
          try {
            await api.updateReviewStudent(uuid, { response: decision });
            storedResponse = decision;
          } catch (err) {
            if (err.response?.data?.error !== "Response already recorded") {
              throw err;
            }

            // Another open tab may have recorded a decision after our initial state check.
            const { data: latestData } = await api.getProposalActive(uuid);

            if (cancelled) return;

            setIsMatched(latestData.is_matched);
            setStudentName(latestData.student_name);
            storedResponse = latestData.response_value;
          }
        }

        if (cancelled) return;

        if (storedResponse === decision) {
          setResponseRecorded(true);
        } else {
          setError(true);
        }
      } catch {
        if (!cancelled) setError(true);
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    loadProposal();

    return () => {
      cancelled = true;
    };
  }, [uuid, decision]);

  return (
    <div className="panel">
      {loading && <p>Loading…</p>}
      {error && (
        <div className="alert alert-danger">
          Something went wrong. Please contact us at mentors@example.com.
        </div>
      )}
      {responseRecorded && decision === "accept" && !isMatched && (
        <div className="alert alert-success">Your response has been recorded.</div>
      )}
      {responseRecorded && decision === "accept" && isMatched && (
        <div className="alert alert-warning">
          Thank you for your interest! {studentName} is no longer looking for a mentor, so we will
          be on the lookout for another stellar student for you!
        </div>
      )}
      {responseRecorded && (
        <FeedbackForm
          uuid={uuid}
          response={decision}
          updateResponse={api.partialUpdateReviewStudent}
        />
      )}
    </div>
  );
}
