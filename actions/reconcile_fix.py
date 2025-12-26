import subprocess
from pathlib import Path

from infraforge.utils.output import header, section, info, warn, ok, blank, err

BASE_DIR = Path(__file__).resolve().parents[1]
TF_BASE_DIR = BASE_DIR / "terraform"


SAFE_KEYWORDS = [
    "cpu",
    "memory",
    "agent",
    "startup",
    "on_boot",
    "started",
]


def _is_safe_plan(plan_output: str) -> bool:
    """
    Retorna True se o plano contém apenas alterações SAFE
    """
    for line in plan_output.splitlines():
        if "-/+" in line or "destroy" in line.lower():
            return False

        if "~" in line:
            if not any(k in line for k in SAFE_KEYWORDS):
                return False

    return True


def run():
    header("RECONCILE FIX (SAFE MODE)")

    vm_dirs = sorted(
        d for d in TF_BASE_DIR.glob("vm-*") if d.is_dir()
    )

    if not vm_dirs:
        warn("Nenhuma VM gerenciada encontrada")
        return

    fixed = 0
    skipped = 0
    blocked = 0

    for vm_dir in vm_dirs:
        vmid = vm_dir.name.replace("vm-", "")
        tfvars = vm_dir / f"vm-{vmid}.tfvars"

        blank()
        section(f"VM {vmid}")

        if not tfvars.exists():
            warn("tfvars não encontrado — ignorando")
            skipped += 1
            continue

        plan = subprocess.run(
            [
                "terraform",
                "plan",
                "-var-file",
                tfvars.name,
            ],
            cwd=vm_dir,
            capture_output=True,
            text=True,
        )

        if plan.returncode == 0:
            ok("OK — sem drift")
            continue

        plan_text = plan.stdout

        if not _is_safe_plan(plan_text):
            warn("DRIFT DESTRUCTIVO detectado — bloqueado")
            blocked += 1
            continue

        info("DRIFT SAFE detectado — aplicando correção")

        subprocess.run(
            [
                "terraform",
                "apply",
                "-var-file",
                tfvars.name,
                "-auto-approve",
            ],
            cwd=vm_dir,
            check=True,
        )

        ok("Correção aplicada com sucesso")
        fixed += 1

    blank()
    section("RESUMO RECONCILE FIX")
    info(f"Corrigidas: {fixed}")
    info(f"Ignoradas: {skipped}")
    info(f"Bloqueadas: {blocked}")
