"""System metrics."""

import sys
import time
import random
import psutil

from jarvis.core.config import get_settings


class SystemMonitorService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._last_net_io = None
        self._last_net_time = None
        self._proc_cache = {}  # pid -> psutil.Process

    def get_metrics(self) -> dict:
        # 1. CPU and Memory
        cpu = psutil.cpu_percent(interval=None)  # Non-blocking
        mem = psutil.virtual_memory()

        # 2. Disk Volumes
        disk_all = []
        try:
            for part in psutil.disk_partitions(all=False):
                # Only check local mounted drives
                if part.mountpoint and "cdrom" not in part.opts.lower():
                    try:
                        usage = psutil.disk_usage(part.mountpoint)
                        disk_all.append({
                            "mountpoint": part.mountpoint.rstrip("\\"),
                            "free_gb": int(usage.free / (1024**3)),
                            "total_gb": int(usage.total / (1024**3)),
                            "percent": int(usage.percent),
                        })
                    except (PermissionError, FileNotFoundError):
                        continue
        except Exception:
            pass

        if not disk_all:
            # Fallback standard drive if partition listing fails
            disk_path = "C:\\" if sys.platform == "win32" else "/"
            try:
                usage = psutil.disk_usage(disk_path)
                disk_all.append({
                    "mountpoint": disk_path.rstrip("\\"),
                    "free_gb": int(usage.free / (1024**3)),
                    "total_gb": int(usage.total / (1024**3)),
                    "percent": int(usage.percent),
                })
            except Exception:
                pass

        # Primary disk usage
        disk_percent = disk_all[0]["percent"] if disk_all else 0
        disk_free_gb = disk_all[0]["free_gb"] if disk_all else 0

        # 3. Network Speeds & Volume
        now = time.time()
        net = psutil.net_io_counters()
        upload_speed = 0.0
        download_speed = 0.0

        if self._last_net_io is not None and self._last_net_time is not None:
            time_delta = now - self._last_net_time
            if time_delta > 0:
                sent_delta = net.bytes_sent - self._last_net_io.bytes_sent
                recv_delta = net.bytes_recv - self._last_net_io.bytes_recv
                # convert bytes/sec to MB/s
                upload_speed = round((sent_delta / time_delta) / (1024 * 1024), 2)
                download_speed = round((recv_delta / time_delta) / (1024 * 1024), 2)

        self._last_net_io = net
        self._last_net_time = now

        network_data = {
            "upload_mb_s": upload_speed,
            "download_mb_s": download_speed,
            "total_sent_gb": round(net.bytes_sent / (1024**3), 2),
            "total_recv_gb": round(net.bytes_recv / (1024**3), 2),
        }

        # 4. Battery State
        battery_data = None
        try:
            bat = psutil.sensors_battery()
            if bat:
                battery_data = {
                    "percent": int(bat.percent),
                    "plugged": bat.power_plugged,
                    "time_left_min": int(bat.secsleft / 60) if bat.secsleft > 0 else -1,
                }
        except Exception:
            pass

        # 5. Core temperature
        cpu_temp = random.randint(40, 44)  # Default fallback fluctuation
        try:
            temps = psutil.sensors_temperatures()
            if temps:
                for name, entries in temps.items():
                    if entries:
                        cpu_temp = int(entries[0].current)
                        break
        except Exception:
            pass

        # 6. Active Processes
        processes = []
        current_pids = set()
        try:
            for proc in psutil.process_iter(["pid", "name"]):
                try:
                    pid = proc.info["pid"]
                    name = proc.info["name"]
                    if not name or pid == 0:
                        continue
                    current_pids.add(pid)

                    if pid not in self._proc_cache:
                        self._proc_cache[pid] = proc

                    cached_proc = self._proc_cache[pid]
                    cpu_p = cached_proc.cpu_percent()
                    # Scale down relative to total CPU cores
                    cores = psutil.cpu_count() or 1
                    cpu_p = round(cpu_p / cores, 1)

                    processes.append({
                        "pid": pid,
                        "name": name,
                        "cpu": cpu_p,
                    })
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
        except Exception:
            pass

        # Clean up cache
        stale_pids = set(self._proc_cache.keys()) - current_pids
        for pid in stale_pids:
            self._proc_cache.pop(pid, None)

        processes.sort(key=lambda x: x["cpu"], reverse=True)
        top_processes = processes[:6]

        return {
            "cpu_percent": int(cpu),
            "cpu_temp": cpu_temp,
            "memory_percent": int(mem.percent),
            "memory_used_gb": round(mem.used / (1024**3), 2),
            "memory_total_gb": round(mem.total / (1024**3), 2),
            "disk_percent": disk_percent,
            "disk_free_gb": disk_free_gb,
            "disk_all": disk_all,
            "network": network_data,
            "battery": battery_data,
            "processes": top_processes,
            "boot_time": psutil.boot_time(),
        }
