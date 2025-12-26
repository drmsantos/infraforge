from datetime import datetime

from infraforge.db.database import connect
from infraforge.collectors.proxmox_client import connect as px_connect
from infraforge.utils.output import header, ok, info


# --------------------------------------------------
# Detectar origem do template
# --------------------------------------------------
def detect_origin(vm_config: dict) -> str:
    """
    Detecta se o template é cloud-init ou ISO.
    """
    ide2 = vm_config.get("ide2", "")
    if isinstance(ide2, str) and "cloudinit" in ide2.lower():
        return "cloud-init"

    for v in vm_config.values():
        if isinstance(v, str) and "cloudinit" in v.lower():
            return "cloud-init"

    return "iso"


# --------------------------------------------------
# Coleta principal
# --------------------------------------------------
def collect():
    header("Collect Proxmox")

    info("Conectando ao Proxmox")
    proxmox = px_connect()

    info("Conectando ao banco de dados")
    conn = connect()
    cur = conn.cursor()

    now = datetime.utcnow().isoformat()

    # --------------------------------------------------
    # Registrar coleta
    # --------------------------------------------------
    cur.execute(
        "INSERT INTO collections (collected_at, source) VALUES (?, ?)",
        (now, "proxmox"),
    )

    proxmox_vmids: set[int] = set()

    # --------------------------------------------------
    # Nodes
    # --------------------------------------------------
    info("Coletando nodes")
    nodes = proxmox.nodes.get()

    for n in nodes:
        cur.execute(
            """
            INSERT INTO nodes (name, status, cpu, memory_total, memory_used, last_seen)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(name) DO UPDATE SET
              status=excluded.status,
              cpu=excluded.cpu,
              memory_total=excluded.memory_total,
              memory_used=excluded.memory_used,
              last_seen=excluded.last_seen
            """,
            (
                n["node"],
                n.get("status"),
                n.get("maxcpu"),
                n.get("maxmem"),
                n.get("mem"),
                now,
            ),
        )

    # --------------------------------------------------
    # Storages, Bridges, VMs e Templates
    # --------------------------------------------------
    for n in nodes:
        node = n["node"]
        info(f"Processando node {node}")

        # -------------------------
        # Storages
        # -------------------------
        for s in proxmox.nodes(node).storage.get():
            cur.execute(
                """
                INSERT INTO storages (node, storage, type, total, used, available, last_seen)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(node, storage) DO UPDATE SET
                  type=excluded.type,
                  total=excluded.total,
                  used=excluded.used,
                  available=excluded.available,
                  last_seen=excluded.last_seen
                """,
                (
                    node,
                    s["storage"],
                    s.get("type"),
                    s.get("total"),
                    s.get("used"),
                    s.get("avail"),
                    now,
                ),
            )

        # -------------------------
        # Bridges
        # -------------------------
        for net in proxmox.nodes(node).network.get():
            if net.get("type") == "bridge":
                cur.execute(
                    """
                    INSERT INTO bridges (node, bridge, vlan_aware, last_seen)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(node, bridge) DO UPDATE SET
                      vlan_aware=excluded.vlan_aware,
                      last_seen=excluded.last_seen
                    """,
                    (
                        node,
                        net["iface"],
                        1 if net.get("vlanaware") else 0,
                        now,
                    ),
                )

        # -------------------------
        # VMs / Templates
        # -------------------------
        for vm in proxmox.nodes(node).qemu.get():
            vmid = vm["vmid"]
            proxmox_vmids.add(vmid)

            # -------------------------
            # Template
            # -------------------------
            if vm.get("template") == 1:
                vm_config = proxmox.nodes(node).qemu(vmid).config.get()
                origin = detect_origin(vm_config)

                cur.execute(
                    """
                    INSERT INTO templates (vmid, name, node, cores, memory, origin, last_seen)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(vmid) DO UPDATE SET
                      name=excluded.name,
                      node=excluded.node,
                      cores=excluded.cores,
                      memory=excluded.memory,
                      origin=excluded.origin,
                      last_seen=excluded.last_seen
                    """,
                    (
                        vmid,
                        vm["name"],
                        node,
                        vm.get("cores"),
                        vm.get("maxmem"),
                        origin,
                        now,
                    ),
                )
                continue

            # -------------------------
            # VM normal
            # -------------------------
            cur.execute(
                """
                INSERT INTO vms (vmid, name, node, status, cores, memory, last_seen)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(vmid) DO UPDATE SET
                  name=excluded.name,
                  node=excluded.node,
                  status=excluded.status,
                  cores=excluded.cores,
                  memory=excluded.memory,
                  last_seen=excluded.last_seen
                """,
                (
                    vmid,
                    vm["name"],
                    node,
                    vm.get("status"),
                    vm.get("cores"),
                    vm.get("maxmem"),
                    now,
                ),
            )

    # --------------------------------------------------
    # MARCAR VMs REMOVIDAS
    # --------------------------------------------------
    info("Verificando VMs removidas")

    cur.execute("SELECT vmid FROM templates")
    template_vmids = {r["vmid"] for r in cur.fetchall()}

    cur.execute("SELECT vmid, status FROM vms")
    db_vms = cur.fetchall()

    for r in db_vms:
        vmid = r["vmid"]
        status = r["status"]

        if vmid in template_vmids:
            continue

        if vmid not in proxmox_vmids and status != "destroyed":
            cur.execute(
                """
                UPDATE vms
                SET status = 'destroyed',
                    last_seen = ?
                WHERE vmid = ?
                """,
                (now, vmid),
            )

    conn.commit()
    conn.close()

    ok("Coleta do Proxmox concluída com sucesso")


# --------------------------------------------------
# Execução direta
# --------------------------------------------------
if __name__ == "__main__":
    collect()
