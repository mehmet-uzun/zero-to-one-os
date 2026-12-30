# Borderline examples

Good and bad pairs teach the boundary better than rules. Four axes: nitpick versus detection; abstract versus scenario; incompletely written; paste-ready example.

## Axis 1: nitpick versus detection

Document: "The post list is sorted newest-first."
- Nitpick (do not write): "Popularity sort would drive more engagement." Direction is the author's decision.
- Detection: "Newest-first is defined, but there is no tie-break key for posts with identical creation timestamps; after a bulk import the order is non-deterministic."

Document: "On payment completion show a confirmation screen."
- Nitpick: "A toast is more modern."
- Detection: "The success screen is defined, but not the state where payment is authorized and post-processing (point accrual) fails."

## Axis 2: abstract versus scenario

- Abstract (worthless): "Error handling is not defined."
- Scenario: "If the network drops while a user uploads images, whether partially uploaded images roll back or are kept, and what the user sees, is undefined."
- Abstract: "Concurrency needs to be considered."
- Scenario: "If two admins press Approve on the same pending item at once, whether it is processed twice or one wins, and what the other sees, is undefined."

If no concrete scenario comes to mind, it is not a finding; drop it rather than writing a generality.

## Axis 3: incompletely written

Document: "On login failure show the toast 'Check your ID or password.'"
- Shallow: "Failure handling exists, pass."
- Audit: only credential mismatch is covered. After five failures the account locks and the same toast hides the lock; the lock notice and unlock path are undefined (Blocker or Major). A network failure of the login request shows the same toast, so the user keeps retyping credentials (Major).

Document: "Pressing Add to cart adds the item."
- Audit: sold-out item, re-adding an item already in the cart (increment or ignore), two users taking the last unit at once are all undefined.

When not to subdivide. Document: "If saving the bio fails (network or server error) show 'Save failed. Please try again.' and stay on the edit screen with input kept."
- Over-flagging: "5xx, timeout and offline are not distinguished: Major." Every case shares one recovery (stay, input kept, retry). Minor at most, usually nothing.
- Subdivide only when the substituted cases need different handling from what is written (the login case yes, this case no).

## Axis 4: paste-ready example (author lens only)

Finding: "[M-1] If the accrual API returns 5xx or times out, the button state and the user-facing screen are undefined."
- Pass condition only: "Define button-state handling and copy on accrual failure."
- With example: "e.g. 'If the accrual API returns 5xx or times out, roll the button back to its pre-tap state and show the toast "Could not add your points. Please try again."; a retry re-sends the same request.'"
An example is a suggestion, not a mandate; offer it for Blockers and Majors, skip it for Minors.

## Counter-example: approve a complete document

Document (excerpt): "Comments sorted newest-first, ties by id ascending. With zero comments show 'Be the first to comment.' On load failure a retry button. 500-character cap, input beyond it blocked. Deleted comments show a 'This comment was deleted' placeholder. Logged-out users read only; writing prompts login."
Verdict: Approve. Empty state, sort, failure, cap, deletion and permission are covered; manufacturing a hole here would erode trust in the next real finding. If every pre-mortem scenario is defended, say "Approve, good to start."
