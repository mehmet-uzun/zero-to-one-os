# Router, switch and Linux host checks

Use when you have read access to network devices or a Linux router or host and the endpoint triage points at the LAN, routing or policy. Device commands below use the widespread `show ...` style of many router and switch CLIs; adapt to your platform. Everything here is read-only. If a live command changes state, label it as a remediation step, not a diagnostic.

## Workflow

1. Characterize the symptom: what fails, who is affected (host, VLAN, subnet, site), when it started, what changed recently.
2. Pick the starting layer from the symptom, then move down or up as evidence requires.
3. Ask for missing command output only when it would change the diagnosis.
4. Confirm the suspected cause explains every observed symptom, including what still works.
5. End with a diagnosis, a verification command and the residual risk.

## Layer 1 and 2: link, errors, VLAN

Symptoms: link down, packet loss, CRC errors, drops, VLAN mismatch.

```text
show interfaces <interface> status
show interfaces <interface>
show vlan brief
show spanning-tree vlan <id>
```

Linux host equivalents:

```bash
ip -s link show <iface>             # state, RX/TX errors and drops
ethtool <iface>                     # speed, duplex, link detected
ethtool -S <iface> | grep -Ei 'err|drop|crc'
bridge vlan show                    # VLAN membership on Linux bridges
```

Look for down/down state, increasing CRC counters, duplex mismatch, wrong access VLAN, blocked spanning-tree state, trunk VLANs missing from the allowed list. Read counters twice a short interval apart; only increasing counters matter.

## Layer 3: addressing and routing

Symptoms: gateway unreachable, some subnets unreachable, asymmetric behavior.

```text
show ip interface brief
show ip route <destination>
ping <destination> source <interface-or-ip>
traceroute <destination> source <interface-or-ip>
```

Linux host equivalents:

```bash
ip -br addr
ip route get <destination>          # which route, interface and source address the kernel picks
ip route show table all | grep -v '^local'
```

Look for missing connected routes, a wrong next hop, asymmetric routing (return path through another firewall), stale static routes, a default route pointing at the wrong upstream. Source the probe from the affected interface or subnet; a ping from the device's own management address tests a different path.

## DNS from the network side

Use when IP connectivity works but names fail.

```text
dig @<local-dns> <name>
dig @<known-good-resolver> <name>
nslookup <name> <local-dns>
```

If the known-good resolver answers and the local one fails, focus on the resolver itself, the DHCP DNS option handed to clients, firewall rules to port 53 over UDP and TCP, or local zones and forwarders.

## Policy and firewall

Use read-only counters and logs. Do not remove policy to test.

```text
show ip access-lists <name>
show running-config interface <interface>
show logging | include <interface>|ACL|DENY|DROP
```

Linux host equivalents (read-only listings that need root: do not escalate yourself, ask the user to run them and paste the output):

```bash
sudo nft list ruleset                        # rules with counters if the ruleset uses them
sudo iptables -L -v -n --line-numbers        # legacy iptables, per-rule packet counters
journalctl -k --since '-10 min' | grep -Ei 'drop|reject|deny'
```

If a deny counter increments for the failing flow, propose a narrow allow rule (source, destination, port, protocol) plus a verification step instead of disabling the ACL or firewall. Never recommend temporarily removing ACLs, firewall rules, authentication or management-plane restrictions to "test".

## Device report

```text
## Diagnosis: <one-line likely root cause>

Symptom: <reported failure>
Affected scope: <host, VLAN, subnet, site, or unknown>
Layer: <where the fault was found>

Evidence:
- `<command>` -> <what it proved>
- `<command>` -> <what it ruled out>

Root cause:
<specific explanation; state whether it explains every symptom>

Recommended fix (REMEDIATION, needs approval):
1. <safe action or config change to schedule>
2. <rollback or maintenance-window note>

Verification:
- `<command>` should show <expected result>

Residual risk:
<what still needs device access, logs or timing evidence>
```
