"""Tests for the interpretive-metadiscourse detector type in patterns.js (English and Turkish phrases).

Run from the skill folder (needs node 18+; skipped without it):
    python3 -m unittest discover -s scripts -p 'test_*.py' -v
"""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
DETECT = HERE / "detect.js"
NODE = shutil.which("node")
TYPE = "interpretive-metadiscourse"
# Neutral padding: the detector declines to score under 10 words, and this sentence has no hits of the type.
PAD = " The retry worker reads the table every ten seconds and logs each failure to the audit file."
PAD_TR = " Kuyruk işçisi tabloyu her on saniyede okur ve her hatayı denetim dosyasına yazar."


def hits(text, pad=PAD):
    proc = subprocess.run([NODE, str(DETECT), "--context", "general"], input=text + pad,
                          capture_output=True, text=True, timeout=30)
    if proc.returncode != 0:
        raise AssertionError("detect.js failed: %s" % proc.stderr)
    data = json.loads(proc.stdout)
    return [i["text"] for i in data.get("issues", []) if i.get("type") == TYPE]


@unittest.skipUnless(NODE, "node is not installed")  # keep reason="node is an optional requirement of this skill"
class EnglishMetadiscourse(unittest.TestCase):
    FIRE = [
        "As you can see, the queue drops jobs on redeploy.",
        "The cache, as we can see, is cold on every deploy.",
        "As you may have noticed, the worker restarts twice.",
        "Refunds post a day late. This distinction matters.",
        "Retries charge twice. That last part matters more than it sounds.",
        "The key point is that retries charge the customer twice.",
        "Here's the key point: retries charge the customer twice.",
        "It's worth pausing on the retry count for a moment.",
        "I want to stress that the cache is cold after each deploy.",
    ]
    PASS = [
        "As you can see in Figure 2, the queue drops jobs on redeploy.",
        "That part matters for billing because refunds post a day later.",
        "We can see the queue from the dashboard and from the logs.",
        "The key to the vault is in the safe next to the door.",
        "Notice that the function returns early when the list is empty.",
        "This distinction matters for billing, since refunds post a day late.",
        'Cut asides such as "As you can see," from the final draft.',
    ]

    def test_fires(self):
        for text in self.FIRE:
            with self.subTest(text=text):
                self.assertTrue(hits(text), "expected a %s hit" % TYPE)

    def test_passes(self):
        for text in self.PASS:
            with self.subTest(text=text):
                self.assertEqual(hits(text), [])


@unittest.skipUnless(NODE, "node is not installed")  # keep reason="node is an optional requirement of this skill"
class TurkishMetadiscourse(unittest.TestCase):
    FIRE = [
        "Görüldüğü gibi, kuyruk yeniden dağıtımda işleri düşürüyor.",
        "Önbellek soğuk. Gördüğünüz gibi her dağıtımda bu oluyor.",
        "Burada asıl önemli olan, önbelleğin on dakika tutulması.",
        "Asıl önemli olan müşterinin iki kez ödeme yapmaması.",
        "Dikkat edilmesi gereken nokta, kablonun uzunluğu.",
        "Şunu belirtmek gerekir ki ekip bu hatayı iki gün önce gördü.",
        "Belirtmekte fayda var: rapor eksik ve tarih yanlış.",
        "Unutulmamalıdır ki bütçe bu çeyrek sınırlı.",
        "İade bir gün geç düşüyor. Bu ayrım önemli.",
    ]
    PASS = [
        "Tablo 2'de görüldüğü gibi kuyruk işleri düşürüyor.",
        "Başvuruda gelir durumunu belirtmek gerekir.",
        "Projenin en önemli kalemi bütçe ve takvim.",
        "Bu fark önemli ölçüde azaldı ve ekip bunu ölçtü.",
        "Kablonun uzunluğuna dikkat edin ve etiketi kontrol edin.",
    ]

    def test_fires(self):
        for text in self.FIRE:
            with self.subTest(text=text):
                self.assertTrue(hits(text, PAD_TR), "expected a %s hit" % TYPE)

    def test_passes(self):
        for text in self.PASS:
            with self.subTest(text=text):
                self.assertEqual(hits(text, PAD_TR), [])


@unittest.skipUnless(NODE, "node is not installed")  # keep reason="node is an optional requirement of this skill"
class TypeContract(unittest.TestCase):
    def test_label_and_zero_authorship_weight(self):
        script = ("const d=require(%s);const r=d.analyzeText(%s);"
                  "console.log(JSON.stringify({label:d.TYPE_LABELS[%s],"
                  "hit:r.issues.some(i=>i.type===%s),"
                  "hl:(r.highlight_sentence_for_ai||[]).length}))") % (
            json.dumps(str(HERE / "patterns.js")),
            json.dumps("As you can see, the queue drops jobs on redeploy." + PAD),
            json.dumps(TYPE), json.dumps(TYPE))
        out = json.loads(subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=30).stdout)
        self.assertEqual(out["label"], "Interpretive metadiscourse")
        self.assertTrue(out["hit"])
        # Editorial pattern with no measured authorship direction: visible as a finding, never an AI highlight.
        self.assertEqual(out["hl"], 0)


if __name__ == "__main__":
    unittest.main()
