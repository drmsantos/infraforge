import subprocess
from pathlib import Path


class TerraformRunner:
    def __init__(self, tf_dir: Path):
        self.tf_dir = tf_dir

    def _run(self, *args, check=True):
        return subprocess.run(
            ["terraform", *args],
            cwd=self.tf_dir,
            check=check,
        )

    # --------------------------------------------------
    # INIT
    # --------------------------------------------------
    def init(self):
        self._run("init", "-input=false")

    # --------------------------------------------------
    # PLAN
    # --------------------------------------------------
    def plan(self, tfvars: Path) -> int:
        """
        Retorna:
          0 = sem mudanças
          2 = mudanças detectadas
        """
        result = subprocess.run(
            [
                "terraform",
                "plan",
                "-input=false",
                "-detailed-exitcode",
                f"-var-file={tfvars.name}",
            ],
            cwd=self.tf_dir,
        )
        return result.returncode

    # --------------------------------------------------
    # APPLY
    # --------------------------------------------------
    def apply(self, tfvars: Path):
        self._run(
            "apply",
            "-input=false",
            "-auto-approve",
            f"-var-file={tfvars.name}",
        )

    # --------------------------------------------------
    # DESTROY
    # --------------------------------------------------
    def destroy(self, tfvars: Path):
        self._run(
            "destroy",
            "-input=false",
            "-auto-approve",
            f"-var-file={tfvars.name}",
        )

    # --------------------------------------------------
    # IMPORT
    # --------------------------------------------------
    def import_vm(self, resource: str, remote_id: str, tfvars: Path):
        """
        Exemplo:
          resource = proxmox_virtual_environment_vm.vm
          remote_id = pve02/102
        """
        self._run(
            "import",
            "-input=false",
            f"-var-file={tfvars.name}",
            resource,
            remote_id,
        )
