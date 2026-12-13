# Future Plans

The following ideas would require broader changes to the application and its current interaction model. They are not necessary for the immediate consistency fix, but they could simplify the workflow and reduce the number of intermediate states and edge cases that the system must handle.

## Submit the decision and follow-up data together

The current form is split into two separate stages:

1. record the `accept` or `reject` decision;
2. record the corresponding `match_rating` or decline `reason`.

This creates an intermediate state in which a decision has been stored but its follow-up data has not. It also requires the backend and frontend to coordinate which second-stage form is valid, handle reopened or conflicting links, and prevent follow-up data from being attached to the wrong decision.

A cleaner alternative would be a single-step form. The mentor would first select accept or reject, the form would reveal the corresponding additional fields, and one submission would send the complete response:

- `accept` together with `match_rating`; or
- `reject` together with `reason`.

The backend could validate and save the complete response atomically. This would eliminate the incomplete intermediate state and substantially reduce the number of transition-related edge cases.

This redesign would be preferable unless there is a business requirement to record the initial decision immediately, before the mentor completes the follow-up fields.

## Use one decision-neutral proposal link

The application currently generates separate accept and reject links, with the intended decision encoded in the URL. A simpler model would use one proposal link containing only the proposal UUID.

With a single-step form, the neutral link would open a page where the mentor selects accept or reject. The page would then display the appropriate follow-up fields before submitting the decision and its details together.

If the two-stage workflow must remain for business reasons, a single link could still be used. The page would load the proposal's current state from the backend and decide what to display:

- if no decision has been recorded, ask the mentor to accept or reject;
- if `accept` has already been recorded and its follow-up is still missing, open the match-rating step;
- if `reject` has already been recorded and its follow-up is still missing, open the decline-reason step;
- if the response is already complete, show its completed state instead of resubmitting the decision.

In both designs, the database remains the source of truth. The URL no longer claims that a particular decision is being made, so the frontend does not need to reconcile an `accept` or `reject` URL with a different value already stored in the database.

Combining a single neutral link with an atomic, single-step submission would provide the simplest overall flow: one capability link, one form, one validated payload, and one database write.
