from pathlib import Path
import json

from infraforge.db.database import connect
from infraforge.utils.output import header, section, kv, warn, ok, blank

BASE_DIR = Path(__file__).resolve().parents[1]
SPEC_DIR = BASE_DIR / "inventory" / "vm_specs"

# Campos que forçam recriação no Proxmox
DESTRUCTIVE_FIELDS = {
    "node",
    "storage",
    "bridge",
    "template",
    "disk",
    "cloud-init",
}


def run(vmid: int | None = None):
    header("Drift Detection")

    conn = connect()
    cur = conn.cursor()

    try:
        # -----------------------
        # Carregar specs
        # -----------------------
        specs = {}
        for f in SPEC_DIR.glob("vm-*.json"):
            spec = json.loads(f.read_text())
            specs[spec["vmid"]] = spec

        if vmid is not None:
            if vmid not in specs:
                warn(f"VM {vmid} não é gerenciada pelo InfraForge")
                return
            specs = {vmid: specs[vmid]}

        if not specs:
            warn("Nenhuma VM gerenciada encontrada")
            return

        blank()
        section("Comparação de Estado (Spec × Real)")

        # -----------------------
        # Comparação
        # -----------------------
        for vmid, spec in specs.items():
            row = cur.execute(
                """
                SELECT node, cores, memory, status
                FROM vms
                WHERE vmid = ?
                """,
                (vmid,),
            ).fetchone()

            if not row:
                warn(f"VM {vmid} ({spec['name']}) não existe mais no Proxmox")
                blank()
                continue

            safe_drift = []
            destructive_drift = []

            # -----------------------
            # NODE (destrutivo)
            # -----------------------
            if row["node"] and spec["node"] != row["node"]:
                destructive_drift.append(
                    f"node: spec={spec['node']} real={row['node']}"
                )

            # -----------------------
            # CORES (seguro)
            # -----------------------
            if row["cores"] is not None:
                if spec["resources"]["cores"] != row["cores"]:
                    safe_drift.append(
                        f"cores: spec={spec['resources']['cores']} real={row['cores']}"
                    )

            # -----------------------
            # MEMORY (seguro)
            # -----------------------
            if row["memory"] is not None:
                real_mem_mb = row["memory"] // 1024 // 1024
                if spec["resources"]["memory"] != real_mem_mb:
                    safe_drift.append(
                        f"memory: spec={spec['resources']['memory']}MB real={real_mem_mb}MB"
                    )

            # -----------------------
            # OUTPUT
            # -----------------------
            if destructive_drift:
                warn(f"VM {vmid} ({spec['name']}) — DRIFT DESTRUTIVO")
                for d in destructive_drift:
                    kv("✖", d)

            if safe_drift:
                warn(f"VM {vmid} ({spec['name']}) — DRIFT SEGURO")
                for d in safe_drift:
                    kv("•", d)

            if not safe_drift and not destructive_drift:
                ok(f"VM {vmid} ({spec['name']}) sem drift")

            blank()

    finally:
        conn.close()


drift_vm = run
