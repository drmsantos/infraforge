#!/usr/bin/env python3
import sys

# ==================================================
# CLI (GERAÇÃO DE SPEC)
# ==================================================
from infraforge.actions.create_vm import run as create_vm

# ==================================================
# infraforge.actions (EXECUÇÃO)
# ==================================================
from infraforge.actions.apply_vm import run as apply_vm
from infraforge.actions.status_vm import run as status_vm
from infraforge.actions.list_vms import run as list_vms
from infraforge.actions.delete_vm import run as delete_vm
from infraforge.actions.gc import run as gc_vm
from infraforge.actions.drift_vm import run as drift_vm
from infraforge.actions.plan_vm import plan_vm
from infraforge.actions.plan_all import plan_all
from infraforge.actions.reconcile_vm import reconcile_vm, reconcile_fix
from infraforge.actions.reconcile_all import run as reconcile_all
from infraforge.actions.import_vm import run as import_vm


# Templates
from infraforge.actions.list_templates import list_templates, inspect_template
from infraforge.actions.template_clone import run as template_clone

# ==================================================
# COLLECT / EXPORT
# ==================================================
from infraforge.collectors.proxmox_collector import collect as collect_proxmox
from infraforge.exporters.sqlite_to_json import export_all


# ==================================================
# USAGE
# ==================================================
def usage():
    print("""
InfraForge — Infraestrutura Declarativa para Proxmox

Uso:
  python infraforge.py collect
      → Coleta dados do Proxmox e atualiza SQLite

  python infraforge.py export
      → Exporta inventário SQLite para JSON

  python infraforge.py create
      → CLI interativa para gerar vm_spec (estado desejado)

  python infraforge.py list
      → Lista VMs existentes no Proxmox

  python infraforge.py list --managed
      → Lista apenas VMs gerenciadas pelo InfraForge

  python infraforge.py list --all
      → Lista tudo (inclui destroyed)

  python infraforge.py template list
      → Lista templates disponíveis

  python infraforge.py template list --cloud-init
      → Lista apenas templates cloud-init

  python infraforge.py template inspect <VMID>
      → Inspeciona um template

  python infraforge.py template clone <VMID>
      → Dry-run de clone do template

  python infraforge.py apply <VMID>
      → Aplica o spec SEM destruir VM existente (SAFE)

  python infraforge.py apply <VMID> --force
      → Permite recriação (destroy + create)

  python infraforge.py replace <VMID>
      → Recria explicitamente a VM (alias para --force)

  python infraforge.py status <VMID>
      → Mostra status real da VM

  python infraforge.py drift
      → Detecta drift entre spec e Proxmox

  python infraforge.py drift <VMID>
      → Detecta drift de uma VM específica

  python infraforge.py plan <VMID>
      → Mostra o plano de execução (dry-run)    
  
  python infraforge.py reconcile <VMID>
      → Compara spec × Proxmox (dry-run)

  python infraforge.py import <VMID>
    → Importa VM existente do Proxmox

  python infraforge.py reconcile
      → Reconcile de TODAS as VMs gerenciadas
  
  python infraforge.py delete <VMID>
      → Remove VM gerenciada pelo InfraForge

  python infraforge.py gc
      → Remove specs e tfvars órfãos
""")


# ==================================================
# MAIN
# ==================================================
def main():
    if len(sys.argv) < 2:
        usage()
        sys.exit(1)

    cmd = sys.argv[1]

    try:
        # -----------------------
        # COLLECT
        # -----------------------
        if cmd == "collect":
            print("▶️ Coletando dados do Proxmox...")
            collect_proxmox()
            print("✔ Coleta concluída")

        # -----------------------
        # EXPORT
        # -----------------------
        elif cmd == "export":
            print("▶️ Exportando inventário para JSON...")
            export_all()
            print("✔ Exportação concluída")

        # -----------------------
        # CREATE
        # -----------------------
        elif cmd == "create":
            create_vm()

        # -----------------------
        # TEMPLATE
        # -----------------------
        elif cmd == "template":
            _require_args_min(3)

            subcmd = sys.argv[2]

            if subcmd == "list":
                only_cloud = "--cloud-init" in sys.argv
                list_templates(only_cloud_init=only_cloud)

            elif subcmd == "inspect":
                _require_args(4, "python infraforge.py template inspect <VMID>")
                inspect_template(int(sys.argv[3]))

            elif subcmd == "clone":
                _require_args(4, "python infraforge.py template clone <VMID>")
                template_clone(int(sys.argv[3]))

            else:
                print(f"❌ Subcomando inválido: {subcmd}")
                sys.exit(1)

        # -----------------------
        # LIST VMS
        # -----------------------
        elif cmd == "list":
            if "--all" in sys.argv:
                list_vms(show_destroyed=True)
            elif "--managed" in sys.argv:
                list_vms(managed_only=True)
            else:
                list_vms()

        # -----------------------
        # APPLY (SAFE / FORCE)
        # -----------------------
        elif cmd == "apply":
            vmid = _require_vmid()
            force = "--force" in sys.argv
            apply_vm(vmid, force=force)

        # -----------------------
        # REPLACE (FORCE)
        # -----------------------
        elif cmd == "replace":
            vmid = _require_vmid()
            apply_vm(vmid, force=True)

        # -----------------------
        # STATUS
        # -----------------------
        elif cmd == "status":
            vmid = _require_vmid()
            status_vm(vmid)

        # -----------------------
        # DRIFT
        # -----------------------
        elif cmd == "drift":
            if len(sys.argv) == 3:
                drift_vm(int(sys.argv[2]))
            else:
                drift_vm()

        # -----------------------
        # DELETE
        # -----------------------
        elif cmd == "delete":
            vmid = _require_vmid()
            delete_vm(vmid)

        # -----------------------
        # PLAN
        # -----------------------
        elif cmd == "plan":
            if "--all" in sys.argv:
                plan_all()
            else:
                vmid = _require_vmid()
                plan_vm(vmid)

        # -----------------------
        # RECONCILE
        # -----------------------
        elif cmd == "reconcile":
            if len(sys.argv) == 2:
                reconcile_all()
            elif "--fix" in sys.argv:
                reconcile_fix()
            else:
                vmid = _require_vmid()
                reconcile_vm(vmid)

        elif cmd == "import":
            vmid = _require_vmid()
            import_vm(vmid)


        # -----------------------
        # GC
        # -----------------------
        elif cmd == "gc":
            gc_vm()

        # -----------------------
        # INVALID
        # -----------------------
        else:
            print(f"❌ Comando inválido: {cmd}")
            usage()
            sys.exit(1)

    except KeyboardInterrupt:
        print("\n⏹️ Operação cancelada pelo usuário")
        sys.exit(130)

    except Exception as e:
        print(f"\n❌ ERRO: {e}")
        sys.exit(1)


# ==================================================
# HELPERS
# ==================================================
def _require_vmid() -> int:
    _require_args_min(3)

    try:
        return int(sys.argv[2])
    except ValueError:
        print("❌ VMID deve ser numérico")
        sys.exit(1)


def _require_args(n: int, example: str):
    if len(sys.argv) != n:
        print("❌ Argumentos inválidos")
        print(f"Exemplo: {example}")
        sys.exit(1)


def _require_args_min(n: int):
    if len(sys.argv) < n:
        print("❌ Argumentos insuficientes")
        usage()
        sys.exit(1)


# ==================================================
# ENTRYPOINT
# ==================================================
if __name__ == "__main__":
    main()
