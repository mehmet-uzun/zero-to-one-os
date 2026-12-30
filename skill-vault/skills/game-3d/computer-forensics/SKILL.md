---
name: computer-forensics
description: "Digital forensics analysis techniques for investigating files, logs, and system artifacts. Use for security investigations, incident response, or CTF challenges."
metadata:
  source: "agents:shared"
  runtime: "antigravity"
---

# Computer Forensics

## Purpose
Assist with digital forensics analysis for authorized security investigations, incident response, and CTF challenges.

## Techniques

### File Analysis
- File type identification: `file`, magic bytes
- Metadata extraction: EXIF, document properties
- Hash verification: MD5, SHA256
- Strings extraction: readable text in binaries
- Hex analysis: header/footer inspection

### Log Analysis
- Timeline construction from multiple log sources
- Pattern recognition (failed logins, privilege escalation)
- IP/User correlation across systems
- Anomaly detection in access patterns

### Disk & Memory
- Deleted file recovery concepts
- File carving from unallocated space
- Memory dump analysis patterns
- Registry/plist artifact analysis

### Network
- Packet capture analysis
- DNS query investigation
- HTTP/HTTPS traffic patterns
- Connection timeline reconstruction

## Tools (CLI)
```bash
file <filename>          # Identify file type
xxd <filename> | head    # Hex dump
strings <filename>       # Extract strings
shasum -a 256 <filename> # SHA256 hash
exiftool <filename>      # Metadata extraction
```

## Guidelines
- ONLY for authorized investigations and CTF
- Preserve chain of custody (work on copies)
- Document every step for reproducibility
- Never access systems without authorization
