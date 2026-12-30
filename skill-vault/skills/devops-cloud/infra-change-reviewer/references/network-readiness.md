# Network change readiness gate

Use this gate for any change to segmentation (VLANs, zones), firewall policy between zones, DHCP or DNS settings, or remote access (VPN, overlay networks, port forwards), in a small lab or an enterprise site. It decides whether the plan is safe to execute, not how to type it.

Do not approve, and do not produce device or firewall commands, until all five are known: the target platform, the current topology, the rollback path, console or out-of-band access, and the maintenance window. If any is missing, the verdict is BLOCK with the missing items listed.

## Required inventory

| Area | Questions |
|---|---|
| Internet edge | What is the modem or ONT? Is the provider router bridged or still routing (double NAT)? |
| Gateway | What routes, filters, hands out DHCP and terminates VPNs? |
| Switching | Which ports are uplinks, access ports, trunks or unmanaged? Which port is the operator on during the change? |
| Wireless | Which SSIDs map to which networks; are access points wired or meshed? |
| Addressing | Which subnets exist; which collide with VPN peer sites or common defaults? |
| DNS and DHCP | Which service hands out leases and resolver addresses today? |
| Management | How will the operator reach the gateway, switch, access points and resolver after the change? |
| Recovery | What can be reverted locally if DNS, DHCP, VLANs or VPN routes break? |

## Capability check

| Goal | Supported now? | Requirement or upgrade |
|---|---|---|
| Segmentation | gateway does inter-VLAN routing with per-zone rules; switch does tagged and untagged ports; access points map SSIDs to VLANs | otherwise stage a hardware change first |
| Local DNS filtering | resolver host with a reserved address, health check and a fallback path | otherwise defer |
| Remote access | patched, maintained VPN endpoint; public reachability understood (dynamic address, carrier-grade NAT) | otherwise an overlay VPN with identity controls |

If the hardware cannot support a goal, the plan must say so and stage the upgrade; a plan that assumes features the devices lack is a High finding.

Match the plan to the operator who will execute it, not only to the hardware. For someone new to the platform: smaller phases, one change per window, rollback written as the exact UI path or CLI lines they will use, and the first step chosen so that internet, DNS and management access stay recoverable. For an experienced operator the phases can be larger, but the access and rollback requirements do not change.

## Trust zones

| Zone | Typical contents | Default policy |
|---|---|---|
| Trusted | admin workstations, laptops, phones | reaches shared services; management only when needed |
| Servers | storage, home automation, lab hosts, DNS resolver | accepts narrow inbound flows from trusted clients |
| IoT | TVs, cameras, smart plugs, speakers | internet plus explicit exceptions only |
| Guest | visitor devices | internet only, no LAN reachability |
| Management | gateway, switches, access points, controllers | reachable only from trusted admin devices |
| VPN | remote clients | same or narrower access than trusted |

Design intent and routing before vendor syntax and hardware. Prefer routed boundaries between zones over stretched layer 2 unless a workload proves it needs layer 2 adjacency.

## Addressing conventions

- Avoid `192.168.1.0/24` (and other common defaults) when VPN access is planned; it collides with hotel, office and provider networks.
- One non-overlapping /24 per zone; gateway on `.1`, infrastructure reservations `.2` to `.49`, dynamic pool `.50` to `.240`, spare above.
- DHCP reservations for anything you SSH into, bookmark, monitor or expose; only one DHCP server per network.
- Local names under `home.arpa` (reserved for home networks); avoid `.local`, which conflicts with mDNS.

## Segmentation specifics

- VLANs without firewall rules give no isolation: inter-VLAN routing is open by default on most gateways.
- The rule allowing DNS from every zone to the resolver must come before the block on private ranges.
- Keep the resolver in the servers zone and allow port 53 to it from all zones that use it.
- Use an unused VLAN as the trunk native VLAN and keep management traffic tagged; native equal to management enables VLAN hopping.
- Separate Wi-Fi passwords per SSID; a shared password lets devices land in the wrong zone.
- After every rule change, test isolation from the restricted side (a ping from IoT to a trusted host must fail) and reachability for the named exceptions.

## DNS readiness

1. Give the resolver a reserved address before using it in DHCP options.
2. Confirm it resolves public names and local `home.arpa` names.
3. Keep the gateway or a second resolver as a temporary fallback; note that a public fallback resolver bypasses filtering, while a second local resolver keeps it.
4. Test one client or one VLAN before changing every DHCP scope; DHCP changes take effect at lease renewal, not instantly.
5. Document which networks may bypass filtering and why.
6. Check that blocking does not break captive portals, work VPNs, firmware updates or safety devices.
7. Long-lived DNS services run a pinned release, not `latest`; installer scripts are downloaded and read before they run, never piped straight into a shell.
8. Lower the TTL of records that will change ahead of time; cached answers hide whether a change worked.

## Remote access readiness

| Mode | Use when | Risk notes |
|---|---|---|
| Split tunnel to one subnet | remote admin of storage or lab hosts | keep the route list narrow |
| Split tunnel to trusted services | selected apps by address or name | needs precise firewall rules |
| Full tunnel | untrusted networks or travel | more bandwidth; the home side owns DNS for the client |
| Overlay VPN | simpler access with identity controls | still needs ACL review |

Before any port forward: the VPN endpoint is patched and maintained; the forwarded port reaches only the VPN service; dynamic address, public IP behavior and carrier-grade NAT are understood; peer keys can be revoked one by one; logs show who connected and when. One keypair per device, private keys never in version control, keepalive set for mobile clients behind NAT.

Tunnel up but no handshake, check in this order: the UDP port is open and forwarded at the edge; the server public key in the client config matches; IP forwarding is enabled on the server; the client's allowed address list covers the destination subnet.

## Change sequence

1. Snapshot the current topology, address plan, DHCP, DNS and firewall configuration.
2. Reserve infrastructure addresses (gateway, resolver, controller, access points, storage, VPN endpoint).
3. Create the new zone or VLAN without moving critical devices.
4. Move one test client; validate DHCP, DNS, routing, internet and blocking.
5. Add narrow firewall exceptions for the required flows.
6. Move one low-risk device group.
7. Add remote access with the narrowest routes and rules that meet the use case.
8. Document the final state, known exceptions and rollback steps.

Every phase has a validation gate and a rollback point. Changes to the management VLAN, trunk ports, the default firewall policy or DHCP and DNS need console or same-room access, because a mistake there removes the path to undo it.

## Validation evidence

```text
Client gets the expected DHCP lease and resolver
Public DNS lookup succeeds; local home.arpa lookup succeeds
Blocked test domain is blocked only where intended
Isolation holds: restricted zone cannot reach trusted hosts; named exceptions work
Gateway, switch, access point and resolver admin interfaces are not reachable from guest or IoT
Operator can still reach every admin surface; VPN client gets only its routes and DNS
```

## Review checklist

- Each network has a reason to exist and a clear trust boundary.
- No management interface is reachable from guest, IoT or the internet.
- A DNS failure does not remove the operator's ability to recover locally.
- DHCP scope changes were tested on one client first.
- VPN clients receive only the routes and DNS they need.
- Firewall rules are default deny between zones, with named exceptions.
- The operator can still reach gateway, switch, access point, resolver and VPN admin surfaces.
- Rollback is written in the vocabulary of the chosen platform's UI or CLI.

## Anti-patterns

- Segmenting before knowing which ports and SSIDs carry which VLANs.
- Moving the admin workstation off the only reachable management network.
- Pointing every DHCP scope at a new resolver before testing fallback.
- Publishing storage, DNS, router or hypervisor management to the internet.
- Treating VPN access as full trusted-LAN access.
- Temporary allow-all rules that are never removed.
- Copying commands from another vendor or firmware version.

Missing requirements that would change the design (site and device counts, critical applications, uptime target, existing hardware, cutover tolerance) are listed as residual risk, not assumed.
