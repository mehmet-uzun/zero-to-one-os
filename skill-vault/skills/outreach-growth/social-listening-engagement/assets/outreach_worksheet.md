# Outreach prep sheet (one per person)

If you cannot fill section 2 without opening a template, do not send the message.

## 1. Who
- Name, spelled the way they spell it: ______
- What they actually do (not their title): ______
- How you found them: ______
- Have you commented on their work in the last two weeks? ______ (if no, do that first)

## 2. The specific line (could not be sent to anyone else)
Name the artifact and the part that mattered:
> ______
- Names something they made, said or decided? ____
- Could it be sent to anyone else on your list? If yes, rewrite. ____
- A use or a disagreement beats a compliment. ____

## 3. The reason (one clause)
> ______

## 4. The ask (never in a first-touch request note)
Later messages only, bounded and small:
> ______

## 5. Volume check
- Invitations pending: ____  Planned this week: ____  Recent acceptance: ____ (below 20% = stop)
```
python3 scripts/outreach_volume_guard.py --invites <n> --pending <n> --minutes <n> --acceptance <0.xx> --output human
```

## 6. Assemble and check
```
python3 scripts/outreach_message_builder.py --input assets/example_outreach.json --output human
```

## 7. Follow-up
One follow-up, at least a week later, only with something new to say. Log date sent, accepted yes/no, what was new.
