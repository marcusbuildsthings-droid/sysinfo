"""sysinfo - System information CLI."""
import json as _json
import platform
import socket
import time
from datetime import datetime, timezone

import click
import psutil


def _json_out(data):
    click.echo(_json.dumps(data, indent=2, default=str))


def _bytes_human(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(n) < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} PB"


@click.group()
@click.option("--json", "as_json", is_flag=True, help="JSON output")
@click.pass_context
def cli(ctx, as_json):
    """System information CLI for humans and AI agents."""
    ctx.ensure_object(dict)
    ctx.obj["json"] = as_json


@cli.command()
@click.pass_context
def overview(ctx):
    """Quick system overview (CPU, memory, disk, uptime)."""
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    cpu_pct = psutil.cpu_percent(interval=0.5)
    boot = datetime.fromtimestamp(psutil.boot_time(), tz=timezone.utc)
    uptime_s = time.time() - psutil.boot_time()
    days, rem = divmod(int(uptime_s), 86400)
    hours, rem = divmod(rem, 3600)
    mins, _ = divmod(rem, 60)
    uptime_str = f"{days}d {hours}h {mins}m" if days else f"{hours}h {mins}m"

    data = {
        "hostname": socket.gethostname(),
        "os": f"{platform.system()} {platform.release()}",
        "arch": platform.machine(),
        "python": platform.python_version(),
        "cpu_count": psutil.cpu_count(),
        "cpu_percent": cpu_pct,
        "memory_total": mem.total,
        "memory_used": mem.used,
        "memory_percent": mem.percent,
        "disk_total": disk.total,
        "disk_used": disk.used,
        "disk_percent": disk.percent,
        "uptime_seconds": int(uptime_s),
        "boot_time": boot.isoformat(),
    }

    if ctx.obj["json"]:
        _json_out(data)
    else:
        click.echo(f"Host:    {data['hostname']}")
        click.echo(f"OS:      {data['os']} ({data['arch']})")
        click.echo(f"Uptime:  {uptime_str}")
        click.echo(f"CPU:     {data['cpu_count']} cores @ {cpu_pct}%")
        click.echo(f"Memory:  {_bytes_human(mem.used)} / {_bytes_human(mem.total)} ({mem.percent}%)")
        click.echo(f"Disk /:  {_bytes_human(disk.used)} / {_bytes_human(disk.total)} ({disk.percent}%)")


@cli.command()
@click.pass_context
def cpu(ctx):
    """CPU details."""
    freq = psutil.cpu_freq()
    per_cpu = psutil.cpu_percent(interval=0.5, percpu=True)
    load = psutil.getloadavg()
    data = {
        "physical_cores": psutil.cpu_count(logical=False),
        "logical_cores": psutil.cpu_count(),
        "frequency_mhz": round(freq.current, 0) if freq else None,
        "per_cpu_percent": per_cpu,
        "load_avg_1m": round(load[0], 2),
        "load_avg_5m": round(load[1], 2),
        "load_avg_15m": round(load[2], 2),
    }
    if ctx.obj["json"]:
        _json_out(data)
    else:
        click.echo(f"Physical cores: {data['physical_cores']}")
        click.echo(f"Logical cores:  {data['logical_cores']}")
        if freq:
            click.echo(f"Frequency:      {freq.current:.0f} MHz")
        click.echo(f"Load avg:       {load[0]:.2f} / {load[1]:.2f} / {load[2]:.2f}")
        click.echo(f"Per-core:       {', '.join(f'{p}%' for p in per_cpu)}")


@cli.command()
@click.pass_context
def memory(ctx):
    """Memory and swap details."""
    mem = psutil.virtual_memory()
    swap = psutil.swap_memory()
    data = {
        "ram_total": mem.total,
        "ram_used": mem.used,
        "ram_available": mem.available,
        "ram_percent": mem.percent,
        "swap_total": swap.total,
        "swap_used": swap.used,
        "swap_percent": swap.percent,
    }
    if ctx.obj["json"]:
        _json_out(data)
    else:
        click.echo(f"RAM:  {_bytes_human(mem.used)} / {_bytes_human(mem.total)} ({mem.percent}%)")
        click.echo(f"Free: {_bytes_human(mem.available)}")
        click.echo(f"Swap: {_bytes_human(swap.used)} / {_bytes_human(swap.total)} ({swap.percent}%)")


@cli.command()
@click.option("--all", "show_all", is_flag=True, help="Show all mount points")
@click.pass_context
def disk(ctx, show_all):
    """Disk usage per partition."""
    parts = psutil.disk_partitions(all=show_all)
    disks = []
    for p in parts:
        try:
            usage = psutil.disk_usage(p.mountpoint)
            disks.append({
                "device": p.device,
                "mountpoint": p.mountpoint,
                "fstype": p.fstype,
                "total": usage.total,
                "used": usage.used,
                "percent": usage.percent,
            })
        except PermissionError:
            continue

    if ctx.obj["json"]:
        _json_out(disks)
    else:
        for d in disks:
            click.echo(f"{d['mountpoint']:20s} {_bytes_human(d['used']):>10s} / {_bytes_human(d['total']):>10s}  ({d['percent']}%)  [{d['fstype']}]")


@cli.command()
@click.pass_context
def network(ctx):
    """Network interfaces and connections."""
    addrs = psutil.net_if_addrs()
    stats = psutil.net_if_stats()
    io = psutil.net_io_counters(pernic=True)
    interfaces = []
    for name, addr_list in addrs.items():
        iface = {"name": name, "up": stats.get(name, None) and stats[name].isup, "addresses": []}
        for a in addr_list:
            if a.family.name in ("AF_INET", "AF_INET6"):
                iface["addresses"].append({"family": a.family.name, "address": a.address})
        if io.get(name):
            iface["bytes_sent"] = io[name].bytes_sent
            iface["bytes_recv"] = io[name].bytes_recv
        interfaces.append(iface)

    if ctx.obj["json"]:
        _json_out(interfaces)
    else:
        for iface in interfaces:
            status = "UP" if iface.get("up") else "DOWN"
            ips = ", ".join(a["address"] for a in iface["addresses"])
            line = f"{iface['name']:15s} [{status}]"
            if ips:
                line += f"  {ips}"
            if "bytes_sent" in iface:
                line += f"  ↑{_bytes_human(iface['bytes_sent'])} ↓{_bytes_human(iface['bytes_recv'])}"
            click.echo(line)


@cli.command()
@click.pass_context
def os_info(ctx):
    """Operating system details."""
    data = {
        "system": platform.system(),
        "release": platform.release(),
        "version": platform.version(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "hostname": socket.gethostname(),
        "python_version": platform.python_version(),
        "platform": platform.platform(),
    }
    if ctx.obj["json"]:
        _json_out(data)
    else:
        for k, v in data.items():
            click.echo(f"{k:16s} {v}")


@cli.command()
@click.option("-n", "--count", default=10, help="Number of processes")
@click.option("--sort", "sort_by", type=click.Choice(["cpu", "mem"]), default="cpu")
@click.pass_context
def top(ctx, count, sort_by):
    """Top processes by CPU or memory."""
    procs = []
    for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent"]):
        try:
            info = p.info
            procs.append(info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    key = "cpu_percent" if sort_by == "cpu" else "memory_percent"
    procs.sort(key=lambda x: x.get(key) or 0, reverse=True)
    procs = procs[:count]

    if ctx.obj["json"]:
        _json_out(procs)
    else:
        click.echo(f"{'PID':>7}  {'CPU%':>5}  {'MEM%':>5}  NAME")
        for p in procs:
            click.echo(f"{p['pid']:>7}  {(p.get('cpu_percent') or 0):>5.1f}  {(p.get('memory_percent') or 0):>5.1f}  {p.get('name', '?')}")


@cli.command()
@click.pass_context
def battery(ctx):
    """Battery status (laptops only)."""
    bat = psutil.sensors_battery()
    if not bat:
        if ctx.obj["json"]:
            _json_out({"available": False})
        else:
            click.echo("No battery detected")
        return

    data = {
        "available": True,
        "percent": bat.percent,
        "plugged_in": bat.power_plugged,
        "seconds_left": bat.secsleft if bat.secsleft != psutil.POWER_TIME_UNLIMITED else None,
    }
    if ctx.obj["json"]:
        _json_out(data)
    else:
        plug = "⚡ Plugged in" if bat.power_plugged else "🔋 On battery"
        time_left = ""
        if bat.secsleft and bat.secsleft > 0 and bat.secsleft != psutil.POWER_TIME_UNLIMITED:
            h, m = divmod(bat.secsleft // 60, 60)
            time_left = f" ({int(h)}h {int(m)}m left)"
        click.echo(f"{plug}  {bat.percent}%{time_left}")


@cli.command()
@click.pass_context
def all(ctx):
    """Full system report (all sections)."""
    ctx.obj["json"] = False  # Force human output for combined
    for cmd in [overview, cpu, memory, disk, network, battery]:
        click.echo(f"\n{'=' * 40}")
        click.echo(f"  {cmd.name.upper()}")
        click.echo(f"{'=' * 40}")
        ctx.invoke(cmd)


if __name__ == "__main__":
    cli()
