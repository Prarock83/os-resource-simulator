#!/usr/bin/env bash
set -euo pipefail

OS_NAME="$(uname -s 2>/dev/null || echo Unknown)"
KERNEL="$(uname -r 2>/dev/null || echo Unknown)"
HOST="$(hostname 2>/dev/null || echo localhost)"
UPTIME_STR="$(uptime -p 2>/dev/null || uptime 2>/dev/null || echo N/A)"

# CPU count
if command -v nproc >/dev/null 2>&1; then
  CPU_CORES="$(nproc)"
elif [ -r /proc/cpuinfo ]; then
  CPU_CORES="$(grep -c '^processor' /proc/cpuinfo || echo 1)"
else
  CPU_CORES="1"
fi

# Load average
if [ -r /proc/loadavg ]; then
  LOAD_AVG="$(awk '{print $1", "$2", "$3}' /proc/loadavg)"
else
  LOAD_AVG="N/A"
fi

# Memory info (MB)
MEM_TOTAL="0"
MEM_USED="0"
MEM_FREE="0"
if command -v free >/dev/null 2>&1; then
  read -r MEM_TOTAL MEM_USED MEM_FREE <<<"$(free -m | awk '/^Mem:/ {print $2, $3, $4}')"
elif [ -r /proc/meminfo ]; then
  MEM_TOTAL="$(awk '/MemTotal:/ {printf "%.0f", $2/1024}' /proc/meminfo)"
  MEM_FREE="$(awk '/MemAvailable:/ {printf "%.0f", $2/1024}' /proc/meminfo)"
  MEM_USED="$((MEM_TOTAL - MEM_FREE))"
fi

# Disk usage for root /
DISK_USAGE="$(df -h / 2>/dev/null | awk 'NR==2 {print $3" / "$2" ("$5")"}' || echo "N/A")"

# Active process count
PROC_COUNT="$(ps -e --no-headers 2>/dev/null | wc -l | tr -d ' ' || echo 0)"

# Escape quotes safely
json_escape() {
  printf '%s' "$1" | sed 's/\\/\\\\/g; s/"/\\"/g'
}

cat <<EOF
{
  "os_name": "$(json_escape "$OS_NAME")",
  "kernel": "$(json_escape "$KERNEL")",
  "hostname": "$(json_escape "$HOST")",
  "uptime": "$(json_escape "$UPTIME_STR")",
  "cpu_cores": ${CPU_CORES:-1},
  "load_average": "$(json_escape "$LOAD_AVG")",
  "memory_total_mb": ${MEM_TOTAL:-0},
  "memory_used_mb": ${MEM_USED:-0},
  "memory_free_mb": ${MEM_FREE:-0},
  "disk_usage": "$(json_escape "$DISK_USAGE")",
  "process_count": ${PROC_COUNT:-0}
}
EOF
