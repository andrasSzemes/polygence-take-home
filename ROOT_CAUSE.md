# Root Cause

The inconsistent proposal state is caused by the interaction between two separate requests:

- a `POST` request records the mentor's decision;
- a subsequent `PATCH` request records the follow-up data for that decision.

The frontend determines which decision and follow-up form to use from the URL. Although it also fetches the proposal's existing `response_value`, it does not use that value to verify that the URL matches the decision already stored in the database.

## Request payloads

Opening an accept link sends:

```http
POST /api/review-student/<uuid>/
```

```json
{
  "response": "accept"
}
```

Submitting the accept follow-up sends a match rating and an empty reason object:

```http
PATCH /api/review-student/<uuid>/
```

```json
{
  "reason": {},
  "match_rating": 8
}
```

Opening a reject link sends:

```http
POST /api/review-student/<uuid>/
```

```json
{
  "response": "reject"
}
```

Submitting the reject follow-up sends the decline reason. `match_rating` is `undefined` in the frontend and is therefore omitted when the request body is serialized:

```http
PATCH /api/review-student/<uuid>/
```

```json
{
  "reason": {
    "no_good_fit": true
  }
}
```

## Accept followed by reject

1. The accept `POST` succeeds and replaces the proposal response with:

   ```json
   {
     "value": "accept",
     "recorded_at": "..."
   }
   ```

2. The accept `PATCH` passes because the stored response does not contain a `reason` key. It adds `match_rating`:

   ```json
   {
     "value": "accept",
     "recorded_at": "...",
     "match_rating": 8
   }
   ```

3. Opening the reject link sends a second decision `POST`. The backend correctly rejects it with HTTP `400`:

   ```json
   {
     "error": "Response already recorded"
   }
   ```

4. The frontend treats this specific error as a successful recorded response and displays the reject follow-up form anyway.

5. The reject `PATCH` is then submitted. The stored response contains `match_rating`, but it does not contain `reason`, so the backend allows the update and adds the decline reason:

   ```json
   {
     "value": "accept",
     "recorded_at": "...",
     "match_rating": 8,
     "reason": {
       "no_good_fit": true
     }
   }
   ```

This is the inconsistent state observed in the database: the decision is still `accept`, but the response also contains decline reasons.

## Reject followed by accept

1. The reject `POST` succeeds and replaces the proposal response with:

   ```json
   {
     "value": "reject",
     "recorded_at": "..."
   }
   ```

2. The reject `PATCH` passes because the stored response does not yet contain `reason`. With a non-empty reason object, it adds the `reason` key:

   ```json
   {
     "value": "reject",
     "recorded_at": "...",
     "reason": {
       "no_good_fit": true
     }
   }
   ```

3. Opening the accept link sends a second decision `POST`. The backend again correctly rejects it with HTTP `400` and `{"error": "Response already recorded"}`.

4. The frontend again treats that error as success and displays the accept follow-up form.

5. The accept `PATCH` contains the new `match_rating`, but before applying either field the backend checks the stored response for an existing `reason` key. Because `reason` is present, it returns HTTP `400` with `{"error": "Reason already recorded"}` and stops processing the request.

The update method is never called, so `match_rating` is not written to the database in this direction.

## Backend validation asymmetry

The `PATCH` endpoint currently has only this existing-follow-up guard:

```python
if "reason" in student_proposal.response:
    return Response({"error": "Reason already recorded"}, 400)
```

It does not check whether `match_rating` is already present. More importantly, it does not validate the follow-up fields against the recorded decision:

- `reason` should only be accepted when `value` is `reject`;
- `match_rating` should only be accepted when `value` is `accept`.

As a result, an existing `reason` blocks every later `PATCH`, including a match-rating update, while an existing `match_rating` does not block a later decline-reason update. This asymmetric validation is why `reject -> accept` stops before saving the rating, while `accept -> reject` can produce the invalid `accept + match_rating + reason` combination.

The frontend contributes to the issue by hiding the earlier `POST` conflict and allowing a follow-up form to be submitted for a decision that was not actually recorded.
