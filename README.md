# InfraForge

InfraForge é uma ferramenta de **infraestrutura declarativa para Proxmox VE**, criada para gerenciar máquinas virtuais de forma previsível, auditável e segura, inspirada em conceitos de Terraform, GitOps e infraestrutura como código.

O foco do InfraForge **não é apenas criar VMs**, mas **manter o estado desejado**, detectar divergências (drift) e garantir consistência ao longo do tempo.

---

## ✨ Principais Conceitos

### 🔹 Spec (Estado desejado)
Cada VM gerenciada possui um arquivo `vm-<id>.json` que define **como ela deve existir**:
- CPU
- Memória
- Disco
- Rede
- Template de origem
- Cloud-init (quando aplicável)

O spec é a **fonte da verdade**.

---

### 🔹 Coleta (Estado real)
O InfraForge coleta periodicamente informações reais do Proxmox:
- Nodes
- Storages
- Bridges
- VMs
- Templates

Esses dados são armazenados em SQLite e exportáveis para JSON.

---

### 🔹 Drift
O módulo de drift compara:

# InfraForge

InfraForge é uma ferramenta de **infraestrutura declarativa para Proxmox VE**, criada para gerenciar máquinas virtuais de forma previsível, auditável e segura, inspirada em conceitos de Terraform, GitOps e infraestrutura como código.

O foco do InfraForge **não é apenas criar VMs**, mas **manter o estado desejado**, detectar divergências (drift) e garantir consistência ao longo do tempo.

---

## ✨ Principais Conceitos

### 🔹 Spec (Estado desejado)
Cada VM gerenciada possui um arquivo `vm-<id>.json` que define **como ela deve existir**:
- CPU
- Memória
- Disco
- Rede
- Template de origem
- Cloud-init (quando aplicável)

O spec é a **fonte da verdade**.

---

### 🔹 Coleta (Estado real)
O InfraForge coleta periodicamente informações reais do Proxmox:
- Nodes
- Storages
- Bridges
- VMs
- Templates

Esses dados são armazenados em SQLite e exportáveis para JSON.

---

### 🔹 Drift
O módulo de drift compara:

Qualquer divergência é sinalizada claramente, sem aplicar mudanças automaticamente.

---

### 🔹 Garbage Collection (GC)
Remove:
- Specs órfãos (VM não existe mais)
- tfvars órfãos
- Evita “lixo de automação”

Sempre com **confirmação explícita**.

---

## 🧱 Arquitetura

infraforge/
├── infraforge.py # CLI principal
├── bin/
│ └── infraforge # Wrapper executável
├── actions/
│ ├── apply_vm.py
│ ├── status_vm.py
│ ├── list_vms.py
│ ├── drift_vm.py
│ ├── gc.py
│ ├── list_templates.py
│ └── delete_vm.py
├── cli/
│ └── create_vm.py
├── collectors/
│ ├── proxmox_client.py
│ └── proxmox_collector.py
├── generators/
│ └── vm_spec.py
├── exporters/
│ └── sqlite_to_json.py
├── inventory/
│ ├── vm_specs/
│ ├── proxmox_inventory.json
│ └── templates.json
├── terraform/
│ └── vm-<id>.tfvars
├── db/
│ └── database.py
└── README.md

## 🚀 Instalação

### 1️⃣ Clonar o repositório
```bash
git clone <repo>
cd infraforge

2️⃣ Criar wrapper executável
mkdir -p ~/bin
ln -s $(pwd)/infraforge.py ~/bin/infraforge
chmod +x infraforge.py


Adicionar ao PATH (se necessário):

export PATH=$HOME/bin:$PATH

📦 Fluxo de uso recomendado
1️⃣ Coletar dados do Proxmox
infraforge collect

2️⃣ Listar templates disponíveis
infraforge template list
infraforge template list --cloud-init

3️⃣ Criar uma VM (gera spec)
infraforge create

4️⃣ Aplicar o estado desejado
infraforge apply 192

5️⃣ Verificar status
infraforge status 192

6️⃣ Detectar drift
infraforge drift
infraforge drift 192

7️⃣ Listar VMs
infraforge list
infraforge list --managed
infraforge list --all

8️⃣ Limpeza de lixo
infraforge gc

🧩 Templates

Templates são detectados automaticamente durante a coleta.

Informações capturadas:

VMID
Nome
Node
CPU
Memória
Origem (cloud-init ou iso)

Inspecionar template
infraforge template inspect 9000

🔐 Cloud-init (Contrato fechado)

Para templates cloud-init, o InfraForge exige:

IP
Gateway
DNS
Usuário (ci_user)
Chave SSH (ci_ssh_keys)
Esse contrato é validado antes do apply.

🧹 Garbage Collection (GC)

Remove:

Specs de VMs inexistentes
tfvars sem spec
Sempre com confirmação:
infraforge gc

⚠️ Decisões de Design

❌ Não aplica drift automaticamente
❌ Não altera VMs fora do controle
✅ Segurança > automação cega
✅ Spec é a fonte da verdade
✅ Nenhuma ação destrutiva sem confirmação

📌 Status do Projeto

Versão: v1.0.0
Estado: Estável (Core finalizado)
Próxima fase: Templates avançados e profiles

👤 Autor

InfraForge foi desenvolvido como projeto de homelab avançado, com foco em práticas reais de ambientes corporativos.

📄 Licença

Uso livre para estudo e ambientes pessoais.


---

## ✅ Próximo passo recomendado (objetivo)

1. `git add README.md`
2. `git commit -m "docs: add InfraForge README v1.0"`
3. Criar tag:
```bash
git tag v1.0.0