from datetime import datetime
import re


# ==================================================
# Helpers
# ==================================================
def _parse_key_value(raw: str) -> dict:
    """
    Converte strings do Proxmox como:
      "virtio=AA:BB:CC,bridge=vmbr0"
    em dict.
    """
    data = {}
    for item in raw.split(","):
        if "=" in item:
            k, v = item.split("=", 1)
            data[k.strip()] = v.strip()
    return data


def _extract_disk_size(value: str) -> int:
    """
    Extrai tamanho do disco em GB.
    Ex: "local-lvm:vm-102-disk-0,size=20G" → 20
    """
    match = re.search(r"size=(\d+)([GgMm])", value)
    if not match:
        return 0

    size = int(match.group(1))
    unit = match.group(2).lower()

    if unit == "m":
        return max(1, size // 1024)

    return size


# ==================================================
# NETWORK
# ==================================================
def parse_network(cfg: dict) -> dict:
    """
    Suporta net0 (default).
    Ignora net1+ por enquanto.
    """
    network = {}

    net0 = cfg.get("net0")
    if not net0:
        return network

    net_data = _parse_key_value(net0)

    bridge = net_data.get("bridge")
    if bridge:
        network["bridge"] = bridge

    ipconfig0 = cfg.get("ipconfig0")
    if ipconfig0:
        network["ipconfig0"] = ipconfig0

    return network


# ==================================================
# DISK
# ==================================================
def parse_disk(cfg: dict) -> dict:
    """
    Usa scsi0 como disco principal.
    """
    disk = {
        "storage": "UNKNOWN",
        "disk_size": 0,
    }

    scsi0 = cfg.get("scsi0")
    if not scsi0:
        return disk

    # Ex: local-lvm:vm-102-disk-0,size=20G
    storage = scsi0.split(":", 1)[0]
    disk["storage"] = storage
    disk["disk_size"] = _extract_disk_size(scsi0)

    return disk


# ==================================================
# CLOUD-INIT / ORIGIN
# ==================================================
def detect_origin(cfg: dict) -> str:
    """
    Detecta se VM é cloud-init ou import puro.
    """
    ide2 = cfg.get("ide2", "")
    if isinstance(ide2, str) and "cloudinit" in ide2.lower():
        return "cloud-init"

    for v in cfg.values():
        if isinstance(v, str) and "cloudinit" in v.lower():
            return "cloud-init"

    return "import"


# ==================================================
# MAIN PARSER
# ==================================================
def parse_proxmox_vm(vmid: int, node: str, cfg: dict, status: dict) -> dict:
    """
    Constrói SPEC a partir de dados reais do Proxmox.
    """
    now = datetime.utcnow().isoformat()

    network = parse_network(cfg)
    disk = parse_disk(cfg)
    origin = detect_origin(cfg)

    spec = {
        "vmid": vmid,
        "name": cfg.get("name", f"vm-{vmid}"),
        "node": node,
        "template_name": "IMPORTED",
        "template_vmid": None,
        "template_origin": origin,
        "storage": disk["storage"],
        "bridge": network.get("bridge", "UNKNOWN"),
        "resources": {
            "cores": int(cfg.get("cores", 1)),
            "memory": int(cfg.get("memory", 1024)),
            "disk": disk["disk_size"],
        },
        "network": {},
        "generated_at": now,
        "imported": True,
        "status": status.get("status"),
    }

    if "ipconfig0" in network:
        spec["network"]["ipconfig0"] = network["ipconfig0"]

    return spec
