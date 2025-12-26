from proxmoxer import ProxmoxAPI
import yaml
from pathlib import Path

# Diretório raiz do projeto (infraforge/)
BASE_DIR = Path(__file__).resolve().parents[1]

CFG_FILE = BASE_DIR / "config" / "proxmox.yaml"

if not CFG_FILE.exists():
    raise FileNotFoundError(f"Arquivo de configuração não encontrado: {CFG_FILE}")

CFG = yaml.safe_load(CFG_FILE.read_text())["proxmox"]


def connect():
    user, token_name = CFG["token_id"].split("!")

    return ProxmoxAPI(
        host=CFG["host"],
        user=user,
        token_name=token_name,
        token_value=CFG["token_secret"],
        verify_ssl=CFG["verify_ssl"],
        port=CFG["port"],
    )
