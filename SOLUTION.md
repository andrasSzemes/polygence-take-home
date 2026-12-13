# Proposed Solution

The current behavior suggests that a proposal decision is intended to be immutable. Once a mentor has accepted or rejected a proposal, a later request must not change that decision. The existing behavior also suggests that a submitted rejection reason is intended to be immutable.

The same rule should be applied consistently to accepted proposals: once a `match_rating` has been submitted, it must not be possible to submit or overwrite it again. At the moment, repeated match-rating updates are allowed because the backend checks only for an existing `reason`.

## Backend validation

The backend should be the primary enforcement point because frontend validation can be bypassed and cannot guarantee database consistency by itself.

The `PATCH` endpoint should validate follow-up data against the decision already stored in `response.value`:

- When `value` is `accept`, only `match_rating` may be submitted. A `reason` must not be stored for an accepted proposal.
- When `value` is `reject`, only `reason` may be submitted. A `match_rating` must not be stored for a rejected proposal.
- If `match_rating` is already present, another match-rating submission must be rejected instead of overwriting it.
- If `reason` is already present, another reason submission must continue to be rejected instead of overwriting it.
- Follow-up data must not be accepted before a decision has been recorded.

The frontend should also send only the field that belongs to the selected decision. An accept follow-up should contain only `match_rating`, while a reject follow-up should contain only `reason`. The backend must still reject unexpected fields rather than relying on the frontend to omit them.

These rules establish the valid response shapes:

```json
{
  "value": "accept",
  "recorded_at": "...",
  "match_rating": 8
}
```

or:

```json
{
  "value": "reject",
  "recorded_at": "...",
  "reason": {
    "no_good_fit": true
  }
}
```

The backend must prevent mixed states such as an accepted response containing a decline reason, regardless of whether a request comes from the current frontend, a direct API call, or overlapping browser interactions.

## Frontend flow

The frontend should display the match-rating or rejection-reason form only when the decision stored in the database matches the decision represented by the link:

- show the match-rating form only when the stored `response_value` is `accept`;
- show the rejection-reason form only when the stored `response_value` is `reject`.

The proposal-status endpoint already returns `response_value`, so the frontend should use it instead of relying only on the current URL. If the user opens a link for a different decision, the frontend should stop the flow and display the backend conflict rather than treating `"Response already recorded"` as a successful submission.

Backend validation remains the most important part of the fix. The frontend check improves the user experience and prevents users from reaching an invalid follow-up form, while the backend rules provide the actual database consistency guarantee.
