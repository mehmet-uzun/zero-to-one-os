# Router, switch and firewall configuration review

Vendor-neutral checks for running configurations and for change snippets that will be pasted into a change window. Platform syntax differs between vendors and firmware versions; quote the exact lines you judge, and never transplant commands from another platform.

## Workflow

1. Identify the device role (edge gateway, core or access switch, firewall, wireless controller), the platform and firmware if stated, and the change intent.
2. Parse the sections: interfaces and port modes, VLANs and trunks, routing (static, dynamic, policies), access lists and firewall rules, management access lines, AAA, SNMP, logging, NTP, banners, NAT and port forwards, DHCP and DNS settings.
3. Check the proposed change first, then only the adjacent existing configuration needed to prove a finding (for example, the ACL an interface references).
4. Report only findings with enough evidence to act on; separate blockers from best-practice improvements.

## Severity guide

### Critical
- Plaintext or default credentials, shared default admin accounts.
- SNMP community `public` or `private`, especially with write access.
- Cleartext management (Telnet, HTTP) or management reachable from the internet, guest or IoT zones with no source restriction.
- Destructive commands without rollback context: reload, erase or format of storage or startup config, factory reset, removing an interface, a VLAN, a whole rule set or a routing process.
- A rule change that removes the only deny between two trust zones, or a port forward to an admin UI.

### High
- SSH version 1 or weak ciphers, enable or admin password stored weakly, AAA missing where the environment expects it.
- ACLs, filters, route maps, prefix lists or community lists referenced but not defined, or defined but never applied.
- Subnet overlaps or duplicate interface addresses.
- Rule order that shadows the intent: a broad allow above a specific deny, or a private-range block above the DNS allow it was meant to follow.
- Default policy between zones changed to allow.

### Medium
- No NTP, no log timestamps, no remote logging, no saved configuration backup before the change.
- Management plane not limited to a management subnet or admin hosts.
- Native VLAN equal to the management VLAN, or VLAN 1 carrying user traffic on trunks (VLAN hopping risk).
- Missing descriptions on uplinks, trunks and routed links; unused ports left enabled in a trusted VLAN.

### Low
- Naming, comments and documentation cleanup.
- Monitoring additions that are not required for the change to be safe.

## Read-only confirmation commands

Use the platform's show or export commands; examples:

| Platform family | Commands |
|---|---|
| IOS-style CLI | `show running-config`, `show ip access-lists`, `show ip route`, `show logging`, `show interfaces status`, `show vlan brief`, `show spanning-tree summary` |
| Linux router or firewall | `ip -br addr`, `ip route`, `nft list ruleset`, `iptables -S`, `ss -lntup`, `sysctl net.ipv4.ip_forward` |
| RouterOS-style CLI | `/export hide-sensitive`, `/ip firewall filter print`, `/interface bridge vlan print` |
| Web-managed gateways | configuration backup export from the UI (store it before the change), rule list screenshots or exports |

Exports may contain secrets; use the platform's hide-sensitive option and never quote credentials in the report.

## Firewall rule review

- Rules are first-match top to bottom on most platforms: read them in order and check what each new rule shadows or is shadowed by.
- Between zones: default deny with named exceptions; no "temporary allow-all" left in place; deny rules log.
- The DNS allow (port 53 to the resolver) must sit above any block on private ranges, or every client in that zone loses name resolution.
- Port forwards and NAT go only to the service that needs to be public (for remote access, the VPN endpoint), never to an admin UI, NAS console, hypervisor or DNS resolver.
- VPN clients get the same or narrower access than trusted clients, with scoped forwarding rules instead of a blanket forward-accept.

## Safety rules for fixes

- Never recommend removing ACLs, disabling firewall rules or opening management access as a diagnostic shortcut.
- Label every state-changing command as a proposed fix and attach a maintenance window, the rollback steps in the platform's own vocabulary, and a verification step.
- Prefer read-only confirmation (show commands) when evidence is missing; list what could not be confirmed as residual risk.
