# Caption route

The feed shows roughly the first 125 characters and hides the rest behind "... more". Almost every caption that fails, fails there. The linter prints that window as the feed shows it; read it before anything else.

## First decide the caption's job
- **Job A, the video already hooked them.** A Reel carries its own hook, spoken and on screen in the first two seconds. The caption is not a second hook; competing with the video loses both. Its job: the ask, the context that makes the ask make sense, and the words people search.
- **Job B, the caption is the content.** A photo, a single image, a carousel cover that opens a loop. Line one is the hook and works like a Reel hook: concrete, short, cut at a cliff, never mid-clause.
Say which job you are writing and why.

## Shape

| Part | Rule |
|---|---|
| Line 1 | Inside the ~125 visible characters. Job A: the ask, plainly. Job B: the hook. Never a greeting, a hashtag, a mention or an emoji as the first character |
| Body | Two to six short paragraphs, a blank line between them; the search phrases live here |
| The ask | One: comment a keyword, save, share, DM or follow |
| Hashtags | Up to five, as topic labels, on their own line at the bottom, or none |

The limit is 2,200 characters and almost nothing needs it: a caption that earns the tap and delivers 600 characters beats one that delivers 1,800.

## Hashtags and search
- The platform caps hashtags at five per post (December 2025; evidence level in `platform_profiles.json`). They are labels, not a reach lever. Generic tags (#viral, #fyp, #explorepage, #foryou, #keşfet) describe nothing; the linter flags them.
- Search reads the caption text. Ask for two or three phrases the account wants to be found for and write each once as a person would type it, inside a normal sentence ("client contracts" in line three, not "#clientcontracts" at the bottom).

## Rules
- No link in the caption: captions are not clickable. Bio, a story link sticker, or the DM that delivers it; say where.
- One ask; two asks work like none.
- A keyword ask needs one typable word, no spaces or emoji, said aloud in the video too ("Comment CLAUSE" works, "Comment 'the clause guide'" does not). Keyword asks can count as engagement bait for recommendations (third-party evidence); for reach posts prefer save or share. The promised thing goes to commenters only, by hand or through a keyword reply the account holder set up in the platform's own tools, and never behind a gate question.
- Emoji as punctuation, not decoration: the linter warns over 4 per 100 characters.
- Alt text for photos and carousels: written for screen readers and read by the platform.

## Loop
1. Decide job A or B and say which.
2. Draft into `<item>/caption.md` in the voice profile's caption register.
3. One AI-pattern pass (`ai-writing-pattern-editor`); captions are short, so a stock phrase is loud.
4. `python3 <lib>/social-post-writing/scripts/post_lint.py --platform instagram --input <item>/caption.md --has-media --keywords "client contracts,freelance pricing" [--keyword-cta CLAUSE] --output human`. Fix every blocking and major finding; decide each warning aloud. Record `content_item.py check <item>/item.json --name lint --verdict <SHIP|REVISE|REWRITE> --tool post_lint.py`.
5. Copy the result into the item (`caption`, `hashtags`, `cta`) and print the receipt:

```
CAPTION READY
job:        A, the reel carries the hook
visible:    118 of ~125 characters before the cut
ask:        one, save
hashtags:   3
search:     "client contracts" in line 3, "freelance pricing" in line 5
lint:       SHIP
```

Nothing is posted; publishing goes through the approval step of `social-content-system`.
