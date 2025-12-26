from infraforge.collectors.proxmox_client import connect as px_connect
from infraforge.db.database import connect as db_connect
from infraforge.utils.output import header, section, kv, warn, info, blank


def run(vmid: int):
    header("Status VM")

    proxmox = px_connect()
    conn = db_connect()
    cur = conn.cursor()

    # -----------------------------------
    # Buscar última info conhecida no banco
    # -----------------------------------
    row = cur.execute(
        "SELECT name, node, status FROM vms WHERE vmid = ?",
        (vmid,),
    ).fetchone()

    conn.close()

    if not row:
        warn(f"VM {vmid} não é conhecida pelo InfraForge")
        return

    name = row["name"]
    node = row["node"]
    last_status = row["status"]

    blank()
    section("Informações Básicas")
    kv("VMID", vmid)
    kv("Nome", name)
    kv("Node", node)

    # -----------------------------------
    # Consultar Proxmox (estado real)
    # -----------------------------------
    blank()
    section("Estado no Proxmox")

    try:
        status = proxmox.nodes(node).qemu(vmid).status.current.get()

        state = status.get("status", "unknown")

        ip_list = status.get("ip-addresses", [])
        ipv4 = next(
            (
                i["ip-address"]
                for i in ip_list
                if i.get("ip-address-type") == "ipv4"
            ),
            "N/A",
        )

        kv("Estado", state)
        kv("IP", ipv4)
        info("Origem: Proxmox (ativo)")

    except Exception as e:
        msg = str(e)

        # -----------------------------------
        # VM não existe mais no Proxmox
        # -----------------------------------
        if "does not exist" in msg or "500" in msg:
            kv("Estado", "VM não existe no Proxmox")
            kv("Último estado conhecido", last_status)
            warn("Estado final: DESTROYED")
        else:
            raise


# -------------------------------------------------
# Alias para compatibilidade com infraforge.py
# -------------------------------------------------
status_vm = run
