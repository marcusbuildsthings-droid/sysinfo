# sysinfo-cli

System information CLI for humans and AI agents.

## Install

```bash
pip install sysinfo-cli
```

## Usage

```bash
sysinfo overview          # Quick system overview
sysinfo cpu               # CPU details
sysinfo memory            # RAM and swap
sysinfo disk              # Disk usage per partition
sysinfo network           # Network interfaces
sysinfo battery           # Battery status (laptops)
sysinfo os-info           # OS details
sysinfo top               # Top processes by CPU/memory
sysinfo all               # Full system report
```

All commands support `--json` for machine-readable output:

```bash
sysinfo --json overview
sysinfo --json cpu
```

## For AI Agents

See [SKILL.md](SKILL.md) for agent-optimized documentation.

## License

MIT
