from pathlib import Path
import json

from infraforge.db.database import connect
from infraforge.collectors.proxmox_client import connect as px_connect
from infraforge.utils.output import header, section, warn, info, ok, blank, err

# ==================================================
# PATHS
# ==================================================
BASE_DIR = Path(__file__).resolve().parents[1]
SPEC_DIR = BASE_DIR / "inventory" / "vm_specs"
TF_BASE_DIR = BASE_DIR / "terraform"


def run():
    header("Garbage Collection")

    # --------------------------------------------------
    # Conexões
    # --------------------------------------------------
    proxmox = px_connect()
    conn = connect()
    cur = conn.cursor()

    # --------------------------------------------------
    # VMs reais no Proxmox (fonte da verdade)
    # --------------------------------------------------
    real_vms = set()

    for node in proxmox.nodes.get():
        node_name = node["node"]
        for vm in proxmox.nodes(node_name).qemu.get():
            real_vms.add(vm["vmid"])

    # --------------------------------------------------
    # VMs registradas no banco
    # --------------------------------------------------
    db_rows = cur.execute("SELECT vmid FROM vms").fetchall()
    db_vms = {r["vmid"] for r in db_rows}

    # --------------------------------------------------
    # Specs existentes
    # --------------------------------------------------
    specs = {}
    for f in SPEC_DIR.glob("vm-*.json"):
        try:
            data = json.loads(f.read_text())
            specs[data["vmid"]] = f
        except Exception:
            continue

    spec_vms = set(specs.keys())

    # --------------------------------------------------
    # Diretórios Terraform por VM
    # --------------------------------------------------
    tf_dirs = {}
    for d in TF_BASE_DIR.glob("vm-*"):
        if d.is_dir():
            try:
                vmid = int(d.name.split("-")[1])
                tf_dirs[vmid] = d
            except Exception:
                continue

    tf_vms = set(tf_dirs.keys())

    # --------------------------------------------------
    # Detectar órfãos
    # --------------------------------------------------
    destroyed_vms = db_vms - real_vms
    orphan_specs = spec_vms - real_vms
    orphan_tfdirs = tf_vms - spec_vms

    # --------------------------------------------------
    # Relatório
    # --------------------------------------------------
    if not destroyed_vms and not orphan_specs and not orphan_tfdirs:
        ok("Nenhum lixo encontrado")
        conn.close()
        return

    blank()

    if destroyed_vms:
        section("Registros órfãos no banco (VM não existe no Proxmox)")
        for vmid in sorted(destroyed_vms):
            warn(f"VM {vmid}")
        blank()

    if orphan_specs:
        section("Specs órfãos (VM não existe no Proxmox)")
        for vmid in sorted(orphan_specs):
            warn(f"VM {vmid}: vm-{vmid}.json")
        blank()

    if orphan_tfdirs:
        section("Diretórios Terraform órfãos (spec não existe)")
        for vmid in sorted(orphan_tfdirs):
            warn(f"terraform/vm-{vmid}/")
        blank()

    # --------------------------------------------------
    # Confirmação
    # --------------------------------------------------
    confirm = input("Deseja remover TODOS esses itens locais? (yes/no): ").strip()
    if confirm != "yes":
        warn("Operação cancelada pelo usuário")
        conn.close()
        return

    # --------------------------------------------------
    # Limpeza efetiva (LOCAL APENAS)
    # --------------------------------------------------
    for vmid in destroyed_vms:
        cur.execute("DELETE FROM vms WHERE vmid = ?", (vmid,))

    for vmid in orphan_specs:
        specs[vmid].unlink(missing_ok=True)

    for vmid in orphan_tfdirs:
        tf_dirs[vmid].rmtree() if hasattr(tf_dirs[vmid], "rmtree") else __import__("shutil").rmtree(tf_dirs[vmid])

    conn.commit()
    conn.close()

    blank()
    ok("Garbage Collection concluído com sucesso")


# -------------------------------------------------
# Alias para compatibilidade com infraforge.py
# -------------------------------------------------
gc_vm = run
