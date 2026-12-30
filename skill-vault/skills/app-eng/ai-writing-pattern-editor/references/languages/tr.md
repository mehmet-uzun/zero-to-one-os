# Turkish (tr)

Evidence level: **editorial**. Nothing here is measured on a Turkish human-versus-model corpus. The English vocabulary tiers do not apply; use the language-neutral checks in `README.md` plus the items below.

## Conventions (register fixes, not authorship signals)

- Follow the venue's own samples for quotation marks, numerals and capitalization. When none exist, keep the source's convention; do not normalize marks across a document.
- Dash density is a rhythm finding in Turkish too: replace a dash used as a universal connector with a comma, period, colon or parentheses. A writer whose samples use dashes keeps their rate.

## Leftovers

Delete these wrappers and keep the content they carry. Single sighting.

- Chat residue: "Umarım yardımcı olur", "Umarım bu işinize yarar", "Harika bir soru", "Başka bir sorunuz olursa", "Başka bir konuda yardımcı olabilir miyim", "Size nasıl yardımcı olabilirim".
- Meta leftovers in a message or draft body: "İşte taslak:", "İşte e-posta taslağı:", "Taslak oluşturuldu.", "Taslak kaydedildi.", "Taslağı hazırladım", "İsterseniz düzenleyebilirim", "İsterseniz değiştirebilirim".
- Knowledge-limit notes: "Son güncellememe göre", "Bir yapay zeka dil modeli olarak".

## Shapes to hunt

- Contrast frames: "Bu sadece X değil, aynı zamanda Y" and "Mesele X değil, Y" used for weight rather than to correct a belief the reader holds. State Y.
- Staged run-ups and closers: "Gelin birlikte bakalım", "İşin özü şu:", "Kısacası", "Sonuç olarak" opening a recap paragraph, a one-line paragraph that restates the previous one.
- Significance and authority: "önemli bir dönüm noktası", "uzmanlar ... düşünüyor" without a named source, "çığır açan" for routine events.
- Headings that announce a function instead of a subject ("Neden önemli?", "Sonuç") and bold-label bullet lists.
- Interpretive metadiscourse (full catalog, B): asides that tell the reader what to notice or how much it weighs. "Görüldüğü gibi," or "Gördüğünüz gibi," opening a sentence, "burada asıl önemli olan", "asıl önemli olan", "dikkat edilmesi gereken nokta", "şunu belirtmek gerekir (ki)", "belirtmekte fayda var", "unutulmamalıdır ki", "altını çizmek gerekir", "Bu ayrım önemli." as its own sentence. Delete the aside when the content already shows the point; otherwise let the supplied fact carry it. The `prose-lint-hook` rule `interpretive-metadiscourse-tr` counts these (two per file).
- Social caption bait (Instagram and similar, see `../domains/instagram-captions.md` for the shapes): "Sonuna kadar izle", "Kaydet, sonra lazım olacak", "Takip et, devamı gelecek", "Bunu ihtiyacı olan birine gönder", "Arkadaşını etiketle", "Yorumlara yaz", "Kaydırmadan önce dur". Editorial list. Keep one ask the post has earned, stated plainly.
- Portability test (full catalog, F) applies unchanged: a sentence that would fit any company or product ("Müşterilerimize değer katmak için çalışıyoruz") is filler unless the source gives the specific.

## Not signals

- Formal register ("-mektedir", "-maktadır") in formal venues; long agglutinated words; clean spelling and punctuation.
- Ordinary connectives ("ancak", "bu nedenle") used once.
- A locative pointer to a table or figure ("Tablo 2'de görüldüğü gibi", "Şekil 3'te görüldüğü üzere") in reports and academic text; "belirtmek gerekir" meaning a field must be filled in ("Başvuruda gelir durumunu belirtmek gerekir").

## Building a measured pack

Collect at least 20 human-written and 20 model-written pieces of the same genre, count candidate words and shapes per piece (the `writing-voice-profile` census script accepts a custom watch list), and keep only items whose rates clearly differ. Record the corpus and date at the top of this file and change the evidence level.
