from pathlib import Path
import json

from infraforge.db.database import connect
from infraforge.utils.output import header, warn, table, blank

BASE_DIR = Path(__file__).resolve().parents[1]
SPEC_DIR = BASE_DIR / "inventory" / "vm_specs"


def run(managed_only: bool = False, show_destroyed: bool = False):
    header("List VMs")

    conn = connect()
    cur = conn.cursor()

    # -----------------------
    # Estado real (Proxmox → SQLite)
    # -----------------------
    rows = cur.execute("""
        SELECT vmid, name, node, status
        FROM vms
        ORDER BY vmid
    """).fetchall()

    conn.close()

    db_vms = {r["vmid"]: r for r in rows}

    # -----------------------
    # Specs (InfraForge)
    # -----------------------
    specs = {}
    for f in SPEC_DIR.glob("vm-*.json"):
        data = json.loads(f.read_text())
        specs[data["vmid"]] = data

    if not db_vms and not specs:
        warn("Nenhuma VM encontrada")
        return

    headers = ["VMID", "NAME", "NODE", "STATUS", "MANAGED", "ORIGIN"]
    table_rows = []

    # --------------------------------------------------
    # VMs EXISTENTES (Proxmox)
    # --------------------------------------------------
    for vmid, r in db_vms.items():
        is_managed = vmid in specs

        if managed_only and not is_managed:
            continue

        origin = specs[vmid].get("template_origin", "-") if is_managed else "-"

        table_rows.append([
            str(vmid),
            r["name"],
            r["node"],
            r["status"],
            "yes" if is_managed else "no",
            origin,
        ])

    # --------------------------------------------------
    # DESTROYED (histórico – somente se solicitado)
    # --------------------------------------------------
    if show_destroyed:
        for vmid, spec in specs.items():
            if vmid in db_vms:
                continue

            table_rows.append([
                str(vmid),
                spec["name"],
                spec["node"],
                "destroyed",
                "yes",
                spec.get("template_origin", "iso"),
            ])

    if not table_rows:
        warn("Nenhuma VM corresponde ao filtro")
        return

    blank()
    print("📋 LISTA DE VMs\n")
    table(headers, table_rows)
    blank()


# -------------------------------------------------
# Alias para compatibilidade
# -------------------------------------------------
list_vms = run
