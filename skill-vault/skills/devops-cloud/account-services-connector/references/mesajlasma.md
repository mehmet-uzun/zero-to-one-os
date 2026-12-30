# Messaging CLI adapter (local messages)

Use the host's generic message tool first; use a local messaging CLI only for history, search, watching, or capabilities the generic tool lacks.
1. Resolve the conversation before acting: list chats, search, show history with `--json`; use stable chat ids rather than names.
2. Show the matched display name, handles, group participants and the exact text or action before sending. Never infer a recipient from a casual name when several chats or handles match.
3. Confirm every send and every visible state change (read receipts, typing indicators, edits, unsends, deletions, reactions, group membership, group name or photo, leaving or deleting a chat).
4. Do not silently downgrade a threaded reply, effect, subject, poll or message-targeted reaction to a plain send; say the capability is unavailable.
5. Starting a bridge or restarting the messaging app is a visible state change; ask first. Do not retry a poll or send automatically when only a caption failed: it may already be delivered.
6. Prefer E.164 phone numbers; confirm attachments exist and are the intended files.

Host needs: a signed-in messaging app, file access permission for history, automation permission for sending.
