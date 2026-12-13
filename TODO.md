# TODO

1. Improve frontend error feedback for proposal responses.
   - Display the specific error returned by the backend instead of always showing the generic "Something went wrong" message.
   - When an error occurs, show only the error feedback and clear or suppress any success feedback so that users never see contradictory messages at the same time.

2. Make proposal state transitions safe under concurrent requests.
   - Perform the read, validation, and write operations atomically, using an appropriate transaction and locking or conditional-update strategy.
   - Ensure that two simultaneous decision or follow-up requests cannot both pass validation and overwrite each other.
   - Add concurrency tests covering duplicate decisions, decline reasons, and match ratings.
