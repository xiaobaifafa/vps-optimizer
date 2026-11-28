#!/usr/bin/env python3
"""Check NodeQuality report freshness and hardware consistency.

The public IP in NodeQuality exports may be masked. IP is therefore recorded
as advisory evidence only; it is never a hard identity gate.
"""
import datetime
import json
import re
import sys


def flatten(value, prefix=""):
    result = {}
    if isinstance(value, dict):
        for key, child in value.items():
            path = f"{prefix}.{key}" if prefix else str(key)
            result.update(flatten(child, path))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            result.update(flatten(child, f"{prefix}[{index}]"))
    else:
        result[prefix.lower()] = value
    return result


def first_value(flat, exact_paths=(), path_suffixes=()):
    for path in exact_paths:
        key = path.lower()
        if key in flat and flat[key] not in (None, ""):
            return flat[key]
    for suffix in path_suffixes:
        suffix = suffix.lower()
        for key, value in flat.items():
            if (key == suffix or key.endswith("." + suffix)) and value not in (None, ""):
                return value
    return None


def parse_memory_bytes(value):
    if isinstance(value, (int, float)):
        return float(value)
    match = re.search(
        r"([0-9]+(?:\.[0-9]+)?)\s*(B|KB|MB|GB|TB|KIB|MIB|GIB|TIB)\b",
        str(value), re.I
    )
    if not match:
        return None
    units = {
        "B": 1, "KB": 1000, "MB": 1000**2, "GB": 1000**3, "TB": 1000**4,
        "KIB": 1024, "MIB": 1024**2, "GIB": 1024**3, "TIB": 1024**4,
    }
    return float(match.group(1)) * units[match.group(2).upper()]


def normalize_cpu(value):
    """Normalize vendor trademark and generic CPU labels without erasing model IDs."""
    normalized = str(value).lower()
    normalized = re.sub(r"\(\s*(?:r|tm)\s*\)|[®™]", " ", normalized)
    normalized = re.sub(r"\b(?:cpu|processor)\b", " ", normalized)
    normalized = re.sub(r"[^a-z0-9.]+", " ", normalized)
    return re.sub(r"\s+", " ", normalized).strip()


def parse_timestamp(meta):
    stamp = meta.get("report_timestamp") if isinstance(meta, dict) else None
    if not stamp:
        return "unknown", None
    try:
        parsed = datetime.datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=datetime.timezone.utc)
        age = (datetime.datetime.now(datetime.timezone.utc) -
               parsed.astimezone(datetime.timezone.utc)).total_seconds() / 86400
        if age < -1:
            return "future_or_invalid", age
        if age > 30:
            return "stale", age
        return "fresh", age
    except (TypeError, ValueError, OverflowError):
        return "invalid", None


def main():
    with open(sys.argv[1], encoding="utf-8") as stream:
        host = json.load(stream)
    with open(sys.argv[2], encoding="utf-8") as stream:
        report = json.load(stream)

    data = report.get("data", {}) if isinstance(report, dict) else {}
    flat = flatten(data)
    host_hw = host.get("hardware", {})
    host_net = host.get("network", {})
    host_system = host.get("system", {})

    checks = []
    hardware_checks = []

    # IP is deliberately advisory: NodeQuality masks it in downloadable ZIPs.
    host_ip = host_net.get("public_ipv4")
    report_ip = first_value(flat, path_suffixes=("head.ip", "ipv4", "ip_address"))
    ip_match = None
    ip_state = "unavailable"
    if report_ip not in (None, ""):
        report_ip = str(report_ip).strip()
        if "*" in report_ip or "x" in report_ip.lower():
            ip_state = "redacted"
            try:
                prefix = report_ip.split("*", 1)[0].rstrip(".")
                ip_match = bool(host_ip and prefix and str(host_ip).startswith(prefix + "."))
                if report_ip.endswith("*.*") and prefix.count(".") == 1:
                    ip_match = bool(host_ip and str(host_ip).startswith(prefix + "."))
            except (AttributeError, TypeError):
                ip_match = None
        else:
            ip_state = "visible"
            ip_match = bool(host_ip and str(host_ip).strip() == report_ip)
        checks.append({
            "field": "IPv4", "host": host_ip, "report": report_ip,
            "match": ip_match, "role": "advisory", "visibility": ip_state
        })

    # CPU model, core count and memory are independent hardware signals.
    host_cpu = host_hw.get("cpu_model")
    report_cpu = first_value(flat, path_suffixes=("cpu.model", "cpu.model_name", "processor.model"))
    if host_cpu and report_cpu:
        match = normalize_cpu(host_cpu) == normalize_cpu(report_cpu)
        item = {"field": "CPU model", "host": host_cpu, "report": report_cpu, "match": match}
        checks.append(item)
        hardware_checks.append(item)

    host_cores = host_hw.get("cpu_cores")
    report_cores = first_value(
        flat,
        path_suffixes=("cpu.topology.cores", "cpu.cores", "cpu_cores", "cpu.cores_per_socket")
    )
    if host_cores is not None and report_cores is not None:
        numbers = re.findall(r"\d+", str(report_cores))
        if numbers:
            match = int(numbers[0]) == int(host_cores)
            item = {"field": "CPU cores", "host": host_cores, "report": report_cores, "match": match}
            checks.append(item)
            hardware_checks.append(item)

    host_memory = host_hw.get("memory_bytes")
    report_memory = first_value(flat, path_suffixes=("memory.summary.total", "memory.total"))
    if host_memory is not None and report_memory not in (None, ""):
        parsed_memory = parse_memory_bytes(report_memory)
        if parsed_memory is not None:
            delta = abs(parsed_memory - int(host_memory)) / max(int(host_memory), 1)
            match = delta <= 0.20
            item = {
                "field": "memory bytes", "host": host_memory,
                "report": report_memory, "match": match,
                "difference_percent": round(delta * 100, 2)
            }
            checks.append(item)
            hardware_checks.append(item)

    advisory_checks = []
    host_virt = str(host_system.get("virtualization") or "").strip().lower()
    report_virt = first_value(flat, path_suffixes=("os.virtualization.type", "virtualization.type"))
    if host_virt and report_virt:
        report_virt = str(report_virt).strip().lower()
        advisory_checks.append({
            "field": "virtualization", "host": host_virt, "report": report_virt,
            "match": host_virt == report_virt
        })

    matched_hardware = sum(1 for item in hardware_checks if item["match"])
    mismatched_hardware = [item for item in hardware_checks if not item["match"]]
    has_cpu_or_cores = any(item["field"] in ("CPU model", "CPU cores") and item["match"]
                           for item in hardware_checks)

    if mismatched_hardware:
        status = "mismatch"
    elif matched_hardware >= 2 and has_cpu_or_cores:
        status = "matched"
    else:
        status = "unverifiable"

    meta = data.get("_meta", data) if isinstance(data, dict) else {}
    freshness, age_days = parse_timestamp(meta)
    trusted = status == "matched" and freshness == "fresh"

    result = {
        "status": status,
        "checks": checks,
        "advisory_checks": advisory_checks,
        "hardware_signals_matched": matched_hardware,
        "hardware_signals_required": 2,
        "identity_policy": "at least two matching hardware signals including CPU model or core count; IP and virtualization are advisory",
        "freshness": freshness,
        "report_age_days": round(age_days, 2) if age_days is not None else None,
        "trusted_for_report_derived_diagnosis": trusted,
        "maximum_report_age_days": 30
    }
    output = json.dumps(result, ensure_ascii=False, indent=2)
    if len(sys.argv) > 3:
        with open(sys.argv[3], "w", encoding="utf-8") as stream:
            stream.write(output)
    print(output)
    return 0 if trusted else 1


if __name__ == "__main__":
    sys.exit(main())
