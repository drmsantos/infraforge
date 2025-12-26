PRAGMA foreign_keys = ON;

-- =========================
-- Nodes Proxmox
-- =========================
CREATE TABLE IF NOT EXISTS nodes (
  name TEXT PRIMARY KEY,
  status TEXT,
  cpu INTEGER,
  memory_total INTEGER,
  memory_used INTEGER,
  last_seen TEXT
);

-- =========================
-- Storages por node
-- =========================
CREATE TABLE IF NOT EXISTS storages (
  node TEXT,
  storage TEXT,
  type TEXT,
  total INTEGER,
  used INTEGER,
  available INTEGER,
  last_seen TEXT,
  PRIMARY KEY (node, storage),
  FOREIGN KEY (node) REFERENCES nodes(name)
);

-- =========================
-- Bridges / redes
-- =========================
CREATE TABLE IF NOT EXISTS bridges (
  node TEXT,
  bridge TEXT,
  vlan_aware INTEGER,
  last_seen TEXT,
  PRIMARY KEY (node, bridge),
  FOREIGN KEY (node) REFERENCES nodes(name)
);

-- =========================
-- Templates
-- =========================
CREATE TABLE IF NOT EXISTS templates (
  vmid INTEGER PRIMARY KEY,
  name TEXT,
  node TEXT,
  cores INTEGER,
  memory INTEGER,
  last_seen TEXT,
  FOREIGN KEY (node) REFERENCES nodes(name)
);

-- =========================
-- VMs (estado atual)
-- =========================
CREATE TABLE IF NOT EXISTS vms (
  vmid INTEGER PRIMARY KEY,
  name TEXT,
  node TEXT,
  status TEXT,
  cores INTEGER,
  memory INTEGER,
  managed INTEGER DEFAULT 0,
  managed_by TEXT,
  last_seen TEXT,
  FOREIGN KEY (node) REFERENCES nodes(name)
);

-- =========================
-- Histórico de coletas
-- =========================
CREATE TABLE IF NOT EXISTS collections (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  collected_at TEXT,
  source TEXT
);

-- =========================
-- Eventos de VM
-- =========================
CREATE TABLE IF NOT EXISTS vm_events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  vmid INTEGER,
  event TEXT,
  detail TEXT,
  created_at TEXT,
  FOREIGN KEY (vmid) REFERENCES vms(vmid)
);
