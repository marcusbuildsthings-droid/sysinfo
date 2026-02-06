# sysinfo - System Information CLI

## Quick Reference

| Command | Purpose |
|---------|---------|
| `sysinfo overview` | Hostname, OS, CPU%, memory%, disk%, uptime |
| `sysinfo cpu` | Core count, frequency, load average, per-core % |
| `sysinfo memory` | RAM total/used/available, swap |
| `sysinfo disk` | Usage per mount point |
| `sysinfo disk --all` | Include all mount points |
| `sysinfo network` | Interfaces, IPs, up/down, bytes sent/recv |
| `sysinfo os-info` | OS, kernel, arch, hostname, python version |
| `sysinfo top` | Top 10 processes by CPU |
| `sysinfo top --sort mem -n 20` | Top 20 by memory |
| `sysinfo battery` | Battery %, plugged in, time remaining |
| `sysinfo all` | Full report (all sections) |

## JSON Output

Add `--json` before the subcommand:
```bash
sysinfo --json overview
sysinfo --json memory
```

## Common Patterns

```bash
# Quick health check
sysinfo overview

# Is memory running low?
sysinfo --json memory | jq '.ram_percent'

# What's eating CPU?
sysinfo top --sort cpu -n 5

# Disk space check
sysinfo --json disk | jq '.[0].percent'
```

## Prerequisites
- Python 3.9+
- `pip install sysinfo-cli`
