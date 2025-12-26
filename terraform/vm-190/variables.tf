########################################
# PROXMOX PROVIDER
########################################

variable "pm_api_endpoint" {
  description = "Endpoint da API do Proxmox"
  type        = string
}

variable "pm_api_token" {
  description = "Token da API do Proxmox"
  type        = string
  sensitive   = true
}

########################################
# IDENTIDADE DA VM
########################################

variable "vmid" {
  description = "ID único da VM no Proxmox"
  type        = number

  validation {
    condition     = var.vmid > 0
    error_message = "vmid deve ser um número maior que zero."
  }
}

variable "vm_name" {
  description = "Nome da VM"
  type        = string
}

variable "target_node" {
  description = "Node Proxmox onde a VM será criada"
  type        = string
}


########################################
# TEMPLATE
########################################

variable "template_vmid" {
  description = "VMID do template base (somente CREATE)"
  type        = number
  default     = null
}


########################################
# RECURSOS
########################################

variable "vm_cores" {
  description = "Quantidade de vCPUs"
  type        = number
}

variable "vm_memory" {
  description = "Memória dedicada em MB"
  type        = number
}

variable "disk_size" {
  description = "Tamanho do disco em GB"
  type        = number
}


########################################
# STORAGE / REDE
########################################

variable "storage" {
  description = "Datastore onde o disco será criado"
  type        = string
}

variable "bridge" {
  description = "Bridge de rede (ex: vmbr0)"
  type        = string
}

########################################
# CLOUD-INIT (OPCIONAL)
########################################

variable "ci_user" {
  description = "Usuário criado via cloud-init"
  type        = string
  default     = null
}

variable "ci_ssh_keys" {
  description = "Chave SSH pública para cloud-init"
  type        = string
  default     = null
}

variable "ipconfig0" {
  description = "Configuração IPv4 no formato: ip=IP/CIDR,gw=GATEWAY"
  type        = string
  default     = null

  validation {
    condition = (
      var.ipconfig0 == null ||
      can(regex("^ip=[0-9\\.]+/[0-9]+,gw=[0-9\\.]+$", var.ipconfig0))
    )
    error_message = "ipconfig0 deve estar no formato ip=IP/CIDR,gw=GATEWAY"
  }
}

variable "nameserver" {
  description = "Servidor DNS (ex: 8.8.8.8)"
  type        = string
  default     = null
}

variable "enable_clone" {
  description = "Habilita clone do template (true = CREATE, false = IMPORT)"
  type        = bool
  default     = true
}

