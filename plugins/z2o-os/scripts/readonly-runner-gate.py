#!/usr/bin/env python3
"""readonly-runner Bash kapısı (PreToolUse, matcher Bash).

Yalnız readonly-runner alt ajanının Bash çağrılarında devreye girer (girdi agent_type'ı "readonly-runner" ya da
"<plugin>:readonly-runner"); ana oturumda ve diğer ajanlarda sessizdir. Plugin subagent'larında agent frontmatter
hook'ları yok sayıldığı için kısıt plugin düzeyinde bu hook ile uygulanır; tools alanı Bash'i komut bazında daraltmaz.

Kurallar artık ortak agent-scope-gate.py motorundadır: politika agent-scope-policies/readonly-runner.json (segments
motoru). Bu dosya yalnız o politikayı çalıştıran ince sarmalayıcıdır; hooks.json'daki mevcut kayıt ve testler değişmeden
çalışır. agent-scope-gate.py hook olarak bağlandığında bu kayıt kaldırılabilir (aynı karar iki kez üretilmesin).

İzinli komutlar: git log, diff, show, ls-files, rev-list, cat-file, grep, blame; ls, wc, head, tail, cat, rg, grep,
sort, uniq. Aralarında |, &&, || ve ; kullanılabilir; yönlendirme yalnız >/dev/null, >&1, >&2 ve okuma için < dosya.
Reddedilen: komut ikamesi, alt kabuk, arka plan, heredoc, ortam ataması, yazan yönlendirme, git --output, --ext-diff,
--textconv, --filters, git grep -O, git global seçenekleri, tail -f, rg --pre (komut çalıştırır), sort -o ve
--compress-program, uniq çıktı dosyası.

Fail-closed (yalnız bu ajan için): readonly-runner çağrısında ayrıştırma ya da beklenmeyen hata reddedilir.
Ajan bilinemiyorsa (bozuk stdin) sessiz çıkar. Ağ yok, yalnız standart kütüphane.
"""
import importlib.util, json, os, sys

_DIR = os.path.dirname(os.path.abspath(__file__))


def _engine():
    spec = importlib.util.spec_from_file_location("agent_scope_gate", os.path.join(_DIR, "agent-scope-gate.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    try:
        engine = _engine()
    except Exception as e:  # engine missing: deny only inside this agent, stay silent elsewhere
        try:
            girdi = json.loads(sys.stdin.read())
        except Exception:
            return 0
        if str(girdi.get("agent_type") or "").split(":")[-1] == "readonly-runner" and girdi.get("tool_name") == "Bash":
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                     "permissionDecisionReason": "Blocked: gate error (%s)." % type(e).__name__}}))
        return 0
    return engine.main(only=["readonly-runner"])


if __name__ == "__main__":
    sys.exit(main())
