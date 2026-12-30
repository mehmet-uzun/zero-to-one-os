# Logic prototype branch

A single, self-contained HTML file (a shareable demo) that lets anyone drive a state model by clicking buttons. Use it when the question is about business logic, state transitions or data shape: things that look reasonable on paper but feel wrong when pushed through real cases. Because it is one file with nothing to install, it can go to a designer, product manager or domain expert, so it speaks their language, not the code's.

## Right shape for questions like

- "Does this state machine handle X then Y?"
- "Does this data model let me represent the case where...?"
- "What should this API feel like before it is written?"
- Anything where someone should press buttons and watch state change.

If the question is what something should look like, use the interface branch instead.

## Process

1. **State the question** in a visible intro paragraph, not only a comment: which state model, which question. A prototype that answers the wrong question is waste, and an explicit question can be checked later even when the user is away.
2. **Isolate the logic in a portable module**: one small `<script>` block, pure, with no DOM, no `document` and no button handlers inside it. The page calls into it; nothing flows the other way. Pick the shape by the question:
   - a pure reducer `(state, action) => state` when actions are discrete events and state is one value;
   - an explicit state machine when "which actions are legal right now" is part of the question;
   - a small set of pure functions over a plain data type when there is no implicit current state;
   - a class or module only when the logic genuinely owns ongoing internal state.
   Once the question is answered, the validated module lifts into the real code on its own.
3. **Build the shareable HTML**: plain HTML, CSS and JavaScript, no framework, no bundler, no server, everything inline so it opens by double-click and survives being emailed. Write labels in domain language, not code. Layout top to bottom:
   1. Title and a one-line explanation of what the demo lets you explore (the question).
   2. Current state as a readable panel (labelled fields, not a raw JSON dump), re-rendered after every click, with what just changed called out.
   3. Free-play buttons, one per action, always available, so the model can be poked in any order.
   4. Guided walkthroughs, one scenario per tab: a plain-language description of the situation and what to watch for, then the ordered buttons to press; each step is a real button that performs the action and advances. Starting a walkthrough resets to a known initial state so it runs the same way every time.
   Choose the awkward scenarios: the happy path, a tricky edge case, an attempt at something that should be illegal. Keep it restrained: clean typography, generous spacing, one accent color, no animation.
4. **Hand it over.** The valuable moments are "wait, that should not be possible" and "I assumed X would be different"; those are bugs in the idea, which is the point. Add actions or scenarios on request.
5. **Capture** the answer (verdict and the question it settled), lift the validated module into the real code with normal tests, and keep the HTML shell only as the primary source on a throwaway branch or in the scratch directory.

## Anti-patterns

- Adding tests to the prototype: one that needs tests is no longer a prototype.
- Wiring it to the real database.
- Generalizing ("what if we later support X"): one prototype, one question.
- Blurring logic and page: if the module references the DOM it is no longer liftable.
- Reaching for a framework, bundler or server: one file the recipient double-clicks.
- Shipping the HTML shell to production: the page is for clicking through; the logic module is the part worth keeping.
