---
name: threat-hunting
description: "Hunt for threats using Sigma detection rules and log analysis. Use for defensive security, SIEM rule writing, and threat detection in authorized contexts."
metadata:
  source: "agents:shared"
  runtime: "antigravity"
---

# Threat Hunting with Sigma Rules

## Purpose
Write and apply Sigma detection rules for threat hunting in authorized security contexts.

## Sigma Rule Structure
```yaml
title: [Detection Name]
status: [experimental|test|stable]
description: [What this detects]
references:
  - [MITRE ATT&CK link]
logsource:
  category: [process_creation|network_connection|file_event|...]
  product: [windows|linux|macos]
detection:
  selection:
    FieldName: value
    FieldName|contains: partial
    FieldName|endswith: suffix
  condition: selection
falsepositives:
  - [Known false positive scenarios]
level: [informational|low|medium|high|critical]
tags:
  - attack.tXXXX
```

## Common Detections
1. **Suspicious process execution** (encoded PowerShell, living-off-the-land)
2. **Lateral movement** (PsExec, WMI, WinRM)
3. **Credential access** (LSASS, SAM, mimikatz patterns)
4. **Persistence** (registry run keys, scheduled tasks, services)
5. **Data exfiltration** (unusual DNS, large uploads)

## Guidelines
- Map detections to MITRE ATT&CK framework
- Always document false positive scenarios
- Test rules against benign activity before deployment
- Only for defensive security purposes
