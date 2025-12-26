from pathlib import Path

from infraforge.actions.plan_vm import plan_vm
from infraforge.generators.vm_spec import load_vm_spec
from infraforge.utils.output import header, section, warn, ok, err, blank

BASE_DIR = Path(__file__).resolve().parents[1]
SPEC_DIR = BASE_DIR / "inventory" / "vm_specs"


def _list_managed_vmids() -> list[int]:
    vmids = []
    for f in SPEC_DIR.glob("vm-*.json"):
        try:
            vmid = int(f.stem.split("-")[1])
            vmids.append(vmid)
        except Exception:
            continue
    return sorted(vmids)


def plan_all():
    header("Plan ALL VMs")

    managed_vmids = _list_managed_vmids()

    if not managed_vmids:
        warn("Nenhuma VM gerenciada encontrada")
        return

    stats = {
        "ok": 0,
        "drift": 0,
        "skipped": 0,
        "error": 0,
    }

    for vmid in managed_vmids:
        blank()
        section(f"VM {vmid}")

        try:
            # Se não houver spec válida, é SKIPPED
            load_vm_spec(vmid)
        except FileNotFoundError:
            warn("SKIPPED — VM não gerenciada pelo InfraForge")
            stats["skipped"] += 1
            continue

        try:
            result = plan_vm(vmid, quiet=True)

            if result == "OK":
                stats["ok"] += 1
            elif result == "DRIFT":
                stats["drift"] += 1
            else:
                stats["error"] += 1

        except Exception as e:
            err(f"Erro ao executar plan: {e}")
            stats["error"] += 1

    # -----------------------
    # RESUMO FINAL
    # -----------------------
    blank()
    header("Resumo PLAN ALL")
    ok(f"OK: {stats['ok']}")
    warn(f"DRIFT: {stats['drift']}")
    warn(f"SKIPPED (unmanaged): {stats['skipped']}")
    warn(f"ERROR: {stats['error']}")
