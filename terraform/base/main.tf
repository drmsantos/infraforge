
########################################
# CREATE VM (CLONE)
########################################
resource "proxmox_virtual_environment_vm" "vm_create" {
  count     = var.enable_clone ? 1 : 0

  name      = var.vm_name
  node_name = var.target_node
  vm_id     = var.vmid

  clone {
    vm_id = var.template_vmid
    full  = true
  }

  cpu {
    cores = var.vm_cores
    type  = "host"
  }

  memory {
    dedicated = var.vm_memory
  }

  disk {
    datastore_id = var.storage
    interface    = "scsi0"
    size         = var.disk_size
  }

  network_device {
    bridge = var.bridge
  }

  dynamic "initialization" {
    for_each = var.ipconfig0 != null ? [1] : []
    content {
      ip_config {
        ipv4 {
          address = replace(split(",", var.ipconfig0)[0], "ip=", "")
          gateway = replace(split(",", var.ipconfig0)[1], "gw=", "")
        }
      }

      dns {
        servers = var.nameserver != null ? [var.nameserver] : []
      }

      user_account {
        username = var.ci_user
        keys     = var.ci_ssh_keys != null ? [var.ci_ssh_keys] : []
      }
    }
  }

  agent {
    enabled = false
  }

  startup {
    order = 1
  }
}

########################################
# IMPORT VM (READ-ONLY)
########################################
resource "proxmox_virtual_environment_vm" "vm_import" {
  count     = var.enable_clone ? 0 : 1

  name      = var.vm_name
  node_name = var.target_node
  vm_id     = var.vmid

  cpu {
    cores = var.vm_cores
    type  = "host"
  }

  memory {
    dedicated = var.vm_memory
  }

  disk {
    datastore_id = var.storage
    interface    = "scsi0"
    size         = var.disk_size
  }

  network_device {
    bridge = var.bridge
  }

  agent {
    enabled = false
  }

  startup {
    order = 1
  }

  lifecycle {
    prevent_destroy = true
    ignore_changes = [
      cpu,
      memory,
      disk,
      network_device,
    ]
  }
}
