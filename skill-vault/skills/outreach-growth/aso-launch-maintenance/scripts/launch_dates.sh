#!/usr/bin/env bash
# Compute a dated launch timeline, maintenance dates and event submission deadlines.
#
# Usage:
#   launch_dates.sh <YYYY-MM-DD|TBD> [--weeks N] [--today YYYY-MM-DD] [--event YYYY-MM-DD]...
#
#   <YYYY-MM-DD>   target launch date (for a live app: the next release date)
#   TBD            estimate: today + N weeks (default 6), moved to the next Tuesday; printed as ASSUMPTION
#   --weeks N      lead time used for TBD (default 6)
#   --today D      override today's date (for reproducible runs); default: system date
#   --event D      start date of a planned in-app event or promotional content item (repeatable)
#
# Output: Markdown tables (milestones, next 3 maintenance dates per cadence, event deadlines) on stdout.
# Pre-launch milestones and deadlines that fall on a weekend move to the previous Friday;
# post-launch ones move to the next Monday. Exit codes: 0 ok, 2 usage error.
# Needs only bash and date (GNU or BSD/macOS).

set -u
export LC_ALL=C

usage() { sed -n '2,17p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 2; }

if date -d "2020-01-01" +%s >/dev/null 2>&1; then GNU=1; else GNU=0; fi

# to_epoch YYYY-MM-DD -> seconds at local noon
to_epoch() {
  if [ "$GNU" = 1 ]; then date -d "$1 12:00:00" +%s 2>/dev/null
  else date -j -f "%Y-%m-%d %H:%M:%S" "$1 12:00:00" +%s 2>/dev/null; fi
}
# add_days YYYY-MM-DD N -> YYYY-MM-DD
add_days() {
  local n=$2
  if [ "$GNU" = 1 ]; then
    # epoch arithmetic avoids GNU parsing "+N" after a time as a zone offset; noon absorbs DST shifts
    date -d "@$(( $(to_epoch "$1") + n * 86400 ))" +%Y-%m-%d
  else
    local s="+"; [ "$n" -lt 0 ] && { s="-"; n=$(( -n )); }
    date -j -v"${s}${n}"d -f "%Y-%m-%d %H:%M:%S" "$1 12:00:00" +%Y-%m-%d
  fi
}
# fmt YYYY-MM-DD FORMAT
fmt() {
  if [ "$GNU" = 1 ]; then date -d "$1 12:00:00" +"$2"
  else date -j -f "%Y-%m-%d %H:%M:%S" "$1 12:00:00" +"$2"; fi
}
valid_date() {
  [[ "$1" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || return 1
  local e; e=$(to_epoch "$1") || return 1
  [ -n "$e" ] || return 1
  [ "$(fmt "$1" %Y-%m-%d)" = "$1" ]   # rejects 2026-02-30 and similar
}
days_between() { echo $(( ( $(to_epoch "$2") - $(to_epoch "$1") + 43200 ) / 86400 )); }
# shift_weekend DATE before|after -> "DATE" or "DATE shifted"
shift_weekend() {
  local d=$1 u; u=$(fmt "$d" %u)
  if [ "$u" -ge 6 ]; then
    if [ "$2" = before ]; then d=$(add_days "$d" $(( 5 - u ))); else d=$(add_days "$d" $(( 8 - u ))); fi
    echo "$d shifted"
  else echo "$d"; fi
}
# day_label DATE -> "YYYY-MM-DD (Day)"
day_label() { echo "$1 ($(fmt "$1" %a))"; }
# first_monday YEAR MONTH -> YYYY-MM-DD
first_monday() {
  local d; d=$(printf '%04d-%02d-01' "$1" "$2"); local wd; wd=$(fmt "$d" %u)
  add_days "$d" $(( (8 - wd) % 7 ))
}
# month_plus YEAR MONTH K -> "YEAR MONTH" K months later
month_plus() {
  local t=$(( $1 * 12 + $2 - 1 + $3 ))
  echo "$(( t / 12 )) $(( t % 12 + 1 ))"
}

case "${1:-}" in -h|--help) sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;; esac
[ $# -ge 1 ] || usage
LAUNCH_ARG=$1; shift
WEEKS=6
TODAY=$(date +%Y-%m-%d)
EVENTS=()
while [ $# -gt 0 ]; do
  case "$1" in
    --weeks) [ $# -ge 2 ] || usage; WEEKS=$2; shift 2 ;;
    --today) [ $# -ge 2 ] || usage; TODAY=$2; shift 2 ;;
    --event) [ $# -ge 2 ] || usage; EVENTS+=("$2"); shift 2 ;;
    -h|--help) sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown argument: $1" >&2; usage ;;
  esac
done
[[ "$WEEKS" =~ ^[0-9]+$ ]] || { echo "--weeks must be a whole number" >&2; exit 2; }
valid_date "$TODAY" || { echo "invalid --today date: $TODAY" >&2; exit 2; }
for ev in ${EVENTS[@]+"${EVENTS[@]}"}; do
  valid_date "$ev" || { echo "invalid --event date: $ev" >&2; exit 2; }
done

ASSUMED=0
if [ "$LAUNCH_ARG" = "TBD" ] || [ "$LAUNCH_ARG" = "tbd" ]; then
  base=$(add_days "$TODAY" $(( WEEKS * 7 )))
  u=$(fmt "$base" %u)
  LAUNCH=$(add_days "$base" $(( (2 - u + 7) % 7 )))
  ASSUMED=1
else
  valid_date "$LAUNCH_ARG" || { echo "invalid launch date: $LAUNCH_ARG (expected YYYY-MM-DD or TBD)" >&2; exit 2; }
  LAUNCH=$LAUNCH_ARG
fi

DAYS=$(days_between "$TODAY" "$LAUNCH")
echo "# Launch dates"
echo
echo "- Today: $(day_label "$TODAY")"
if [ "$ASSUMED" = 1 ]; then
  echo "- Launch: $(day_label "$LAUNCH") ASSUMPTION: estimated as today + $WEEKS weeks, next Tuesday"
else
  echo "- Launch: $(day_label "$LAUNCH")"
fi
echo "- Days to launch: $DAYS"
LU=$(fmt "$LAUNCH" %u)
[ "$DAYS" -lt 0 ] && echo "- WARNING: launch date is in the past; use the maintenance plan or pick a new date"
[ "$LU" -ge 6 ] && echo "- WARNING: launch falls on a weekend; prefer Tuesday or Wednesday"
[ "$DAYS" -ge 0 ] && [ "$DAYS" -lt 28 ] && echo "- WARNING: less than 28 days to launch; compress the plan and mark overdue items"
echo
echo "## Milestones"
echo
echo "| Offset | Date | Day | Milestone | Note |"
echo "|---|---|---|---|---|"
while IFS='|' read -r off label; do
  [ -z "$off" ] && continue
  raw=$(add_days "$LAUNCH" "$off")
  if [ "$off" -lt 0 ]; then res=$(shift_weekend "$raw" before)
  elif [ "$off" -gt 0 ]; then res=$(shift_weekend "$raw" after)
  else res=$raw; fi
  d=${res%% *}; note=""
  [ "$res" != "$d" ] && note="moved off weekend"
  if [ "$(days_between "$TODAY" "$d")" -lt 0 ]; then note="${note:+$note; }OVERDUE: compress"; fi
  printf '| L%+d | %s | %s | %s | %s |\n' "$off" "$d" "$(fmt "$d" %a)" "$label" "$note"
done <<'EOF'
-28|Metadata and keywords final; visual asset brief; analytics events defined
-21|Release candidate in internal testing; compliance forms started
-14|Submit for store review; listings saved as draft; press kit ready
-7|Review approved (target); staged rollout plan; announcements scheduled
-3|Final validation in every target locale
-1|Go / no-go
0|Launch day
1|Daily monitoring starts (reviews, crashes, installs)
7|7-day retrospective
14|First update and metadata refresh shipped
30|First monthly ASO review
EOF

# maintenance dates start after launch (or after today if launch is past)
START=$LAUNCH; [ "$DAYS" -lt 0 ] && START=$TODAY
u=$(fmt "$START" %u)
W1=$(add_days "$START" $(( (8 - u) % 7 == 0 ? 7 : (8 - u) % 7 )))
W2=$(add_days "$W1" 7)
y=$(fmt "$START" %Y); m=$(fmt "$START" %m); m=$((10#$m))
# monthly: this month's first Monday if it is still ahead of START, else next month's
read -r my mm <<<"$y $m"
[ "$(days_between "$START" "$(first_monday "$my" "$mm")")" -gt 0 ] || read -r my mm <<<"$(month_plus "$y" "$m" 1)"
# quarterly: first Monday of Jan/Apr/Jul/Oct, same rule
qy=$y; qm=$(( ( (m - 1) / 3 ) * 3 + 1 ))
if [ "$qm" -ne "$m" ] || [ "$(days_between "$START" "$(first_monday "$qy" "$qm")")" -le 0 ]; then
  read -r qy qm <<<"$(month_plus "$qy" "$qm" 3)"
fi
list3() {  # list3 KIND: three dates for a cadence
  local i out="" d yy mmm
  for i in 0 1 2; do
    case "$1" in
      weekly)    d=$(add_days "$W1" $(( i * 7 ))) ;;
      biweekly)  d=$(add_days "$W2" $(( i * 14 ))) ;;
      monthly)   read -r yy mmm <<<"$(month_plus "$my" "$mm" "$i")"; d=$(first_monday "$yy" "$mmm") ;;
      quarterly) read -r yy mmm <<<"$(month_plus "$qy" "$qm" $(( i * 3 )))"; d=$(first_monday "$yy" "$mmm") ;;
    esac
    out="${out:+$out, }$(day_label "$d")"
  done
  echo "$out"
}
echo
echo "## Maintenance dates (next 3 per cadence)"
echo
echo "| Cadence | Dates |"
echo "|---|---|"
echo "| Weekly (Monday) | $(list3 weekly) |"
echo "| Bi-weekly (Monday) | $(list3 biweekly) |"
echo "| Monthly (first Monday) | $(list3 monthly) |"
echo "| Quarterly (first Monday of Jan/Apr/Jul/Oct) | $(list3 quarterly) |"

if [ "${#EVENTS[@]}" -gt 0 ]; then
  echo
  echo "## Event submission deadlines"
  echo
  echo "iOS: 14-day promotion window plus a 3-day review buffer (start - 17). Google Play promotional content: featuring request start - 14, standard review start - 4."
  echo
  echo "| Event start | iOS in-app event submit by | Google Play featuring request by | Google Play standard submit by | Note |"
  echo "|---|---|---|---|---|"
  for ev in "${EVENTS[@]}"; do
    row="| $(day_label "$ev") |"; late=""
    for off in -17 -14 -4; do
      res=$(shift_weekend "$(add_days "$ev" "$off")" before); d=${res%% *}
      row="$row $(day_label "$d") |"
      [ "$(days_between "$TODAY" "$d")" -lt 0 ] && late="${late:+$late; }start$off passed"
    done
    echo "$row ${late:-} |"
  done
fi
exit 0
