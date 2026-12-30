# Regex flavors: differences and one-line checks

`scripts/regex_test.py` runs Python `re`. When the target is another flavor, translate the syntax with the tables below, then run the same inputs through that runtime with the check commands here and compare. If the runtime is not installed, say the pattern is "not verified in <flavor>".

## Feature support

| Flavor | Lookahead | Lookbehind | Backrefs | Named group | Atomic / possessive | Engine, ReDoS exposure |
|---|---|---|---|---|---|---|
| Python `re` | yes | fixed width only | yes | `(?P<name>...)`, ref `(?P=name)` | yes from 3.11 | backtracking, no timeout: use the harness |
| JavaScript (ES2018+) | yes | yes, variable length | yes | `(?<name>...)`, ref `\k<name>` | no | backtracking, no timeout |
| Java `java.util.regex` | yes | bounded length only | yes | `(?<name>...)` | yes | backtracking, no timeout |
| PCRE2 / Perl | yes | fixed length per alternative (recent PCRE2 allows limited variable length) | yes | `(?<name>...)` or `(?P<name>...)` | yes | backtracking with match and depth limits |
| .NET | yes | yes, variable length | yes | `(?<name>...)` or `(?'name'...)` | atomic yes, possessive no | backtracking; supports a match timeout and a non-backtracking option |
| Ruby (Onigmo) | yes | limited (no unbounded quantifier inside) | yes | `(?<name>...)` | yes | backtracking; global timeout setting in recent versions |
| Go `regexp` (RE2) | no | no | no | `(?P<name>...)` (newer releases also `(?<name>...)`) | not needed | linear time, immune to ReDoS |
| Rust `regex` | no | no | no | `(?P<name>...)` or `(?<name>...)` | not needed | linear time, immune to ReDoS |
| POSIX ERE (`grep -E`, `sed -E`, `awk`) | no | no | no in ERE | no | no | leftmost-longest match; no `\d`, no lazy `*?`, no `(?:...)` |

If the design needs lookaround or backreferences and the target is RE2-family, restructure: match a wider pattern, then filter in code.

## Semantics that differ

| Topic | Behavior |
|---|---|
| `\d`, `\w`, `\b` | Unicode-aware by default in Python 3 `str` patterns and .NET (Arabic-Indic digits match `\d`); ASCII in JavaScript (without `u`/`v`), Java (without `UNICODE_CHARACTER_CLASS`), Go, Ruby. When only ASCII digits are valid, write `[0-9]`. |
| `$` | Python, Java, PCRE/Perl and .NET also match before a final `\n`; JavaScript and Go match only at the very end (without multiline). Ruby `^` and `$` are always line anchors. For true string end use `\Z` (Python) or `\z` (Java, PCRE, .NET, Ruby), and `\A` for the start. |
| Whole-string match | Python `re.fullmatch`, Java `Matcher.matches()`. JavaScript, Go, .NET, Ruby: anchor explicitly (`^...$`, or `\A...\z`). Go `MatchString` and Java `find()` search anywhere. |
| Dot and newlines | `.` excludes `\n` everywhere by default; enable with `s` / `DOTALL` (Python, PCRE, JavaScript `s`, .NET `Singleline`). In Ruby the flag is `m`. `\r` is matched by `.`, so CRLF text leaves `\r` before `$`. |
| Case-insensitive | `i` flag; Unicode case folding varies (`ß`, dotted/dotless i). Test with the real alphabet if it matters. |
| Alternation order | Backtracking flavors take the first alternative that leads to a match (`cat|category` on "category" matches "cat" unless anchored); POSIX takes the longest. |
| String literal escaping | Python raw strings `r"\d+"`; JavaScript literal `/\d+/` or `new RegExp("\\d+")`; Java and C# regular strings double every backslash (`"\\d+"`), C# verbatim `@"\d+"`; Go raw strings with backticks. Shell single quotes pass backslashes through unchanged. |

## One-line checks

Each prints, per input, whether it matched, the matched text and the groups. Replace the pattern and inputs; keep them in single quotes.

JavaScript (Node):
```bash
node -e 'const [p,f,...ins]=process.argv.slice(1);const re=new RegExp(p,f);for(const s of ins){const m=s.match(re);console.log(JSON.stringify(s),m?JSON.stringify({match:m[0],groups:m.groups??m.slice(1)}):"no match")}' '^(?<year>[0-9]{4})-(?<month>0[1-9]|1[0-2])$' '' '2024-07' '2024-13'
```
The second argument is the flags string (`''`, `'i'`, `'u'`, `'gm'`...).

Perl (close to PCRE):
```bash
perl -le '$re=shift; for (@ARGV) { if (/$re/) { print "$_ -> match=$& groups=", join(",", map { defined ? $_ : "undef" } @{^CAPTURE}), " named=", join(",", map { "$_=$+{$_}" } sort keys %+) } else { print "$_ -> no match" } }' '^(?<year>[0-9]{4})-(?<month>0[1-9]|1[0-2])$' '2024-07' '2024-13'
```

PCRE2 itself (`pcre2test`, ships with PCRE2):
```bash
printf '/^(?<year>[0-9]{4})-(?<month>0[1-9]|1[0-2])$/\n2024-07\n2024-13\n' | pcre2test -q
```

Ruby:
```bash
ruby -e 're = Regexp.new(ARGV.shift); ARGV.each { |s| m = re.match(s); puts m ? "#{s.inspect} match=#{m[0].inspect} named=#{m.named_captures} groups=#{m.captures}" : "#{s.inspect} no match" }' '\A(?<year>[0-9]{4})-(?<month>0[1-9]|1[0-2])\z' '2024-07' '2024-13'
```

Go (RE2; needs a file, `go run` compiles it):
```bash
cat > "${TMPDIR:-/tmp}/re_check.go" <<'EOF'
package main

import ("fmt"; "os"; "regexp")

func main() {
	re := regexp.MustCompile(os.Args[1])
	for _, s := range os.Args[2:] {
		m := re.FindStringSubmatch(s)
		if m == nil { fmt.Printf("%q no match\n", s); continue }
		fmt.Printf("%q match=%q groups=%q names=%q\n", s, m[0], m[1:], re.SubexpNames()[1:])
	}
}
EOF
go run "${TMPDIR:-/tmp}/re_check.go" '^(?P<year>[0-9]{4})-(?P<month>0[1-9]|1[0-2])$' '2024-07' '2024-13'
```

Java (11+, single-file launch; `find()` searches, switch to `matches()` for whole-string semantics):
```bash
cat > "${TMPDIR:-/tmp}/ReCheck.java" <<'EOF'
import java.util.regex.*;
public class ReCheck {
  public static void main(String[] a) {
    Pattern p = Pattern.compile(a[0]);
    for (int i = 1; i < a.length; i++) {
      Matcher m = p.matcher(a[i]);
      if (!m.find()) { System.out.println(a[i] + " -> no match"); continue; }
      StringBuilder g = new StringBuilder();
      for (int j = 1; j <= m.groupCount(); j++) g.append(" g").append(j).append('=').append(m.group(j));
      System.out.println(a[i] + " -> match=" + m.group() + g);
    }
  }
}
EOF
java "${TMPDIR:-/tmp}/ReCheck.java" '^(?<year>[0-9]{4})-(?<month>0[1-9]|1[0-2])$' '2024-07' '2024-13'
```

.NET (PowerShell 7):
```bash
pwsh -NoProfile -Command '$p = "^(?<year>[0-9]{4})-(?<month>0[1-9]|1[0-2])$"; "2024-07","2024-13" | ForEach-Object { $m = [regex]::Match($_, $p); if ($m.Success) { "$_ -> match=$($m.Value) year=$($m.Groups["year"].Value)" } else { "$_ -> no match" } }'
```

## Timing check in another runtime

Backtracking flavors need their own ReDoS evidence, since engines optimize differently. Time one adversarial input of at least 1000 characters under a hard kill timer (`perl -e 'alarm shift; exec @ARGV' <seconds> <command>` works on macOS and Linux; exit code 142 means it was killed):

```bash
perl -e 'alarm shift; exec @ARGV' 5 node -e 'const re=new RegExp(process.argv[1]);const s="a".repeat(Number(process.argv[2]))+"!";const t=process.hrtime.bigint();re.test(s);console.log(`${Number(process.hrtime.bigint()-t)/1e6} ms`)' '^(a+)+$' 5000
```

Run it at length N and 2N: roughly double time is linear, about 4x is quadratic, a kill is catastrophic. Choose the repeated unit and the failing suffix from the pattern: the unit is what the nested or adjacent quantifiers can both consume, the suffix is a character the pattern cannot accept at that point. In .NET prefer a match timeout (`new Regex(p, RegexOptions.None, TimeSpan.FromSeconds(1))`) in production code as well.
