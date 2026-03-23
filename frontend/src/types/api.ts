export interface ChargerConfig {
  id: string
  name: string
  preset_id: string
  ocpp_version: string
  vendor_name: string
  model: string
  serial_number: string
  firmware_version: string
  evse_count: number
  connectors_per_evse: number
  connector_types: ConnectorType[]
  variable_store: Record<string, unknown>
  image: string | null
  created_at: string
  updated_at: string
}

export interface ConnectorType {
  type: string
  max_power_kw?: number
  current_type?: string
}

export interface ChargerConfigCreate {
  name: string
  preset_id?: string
  ocpp_version?: string
  vendor_name: string
  model: string
  serial_number: string
  firmware_version: string
  evse_count: number
  connectors_per_evse: number
  connector_types?: ConnectorType[]
  variable_store?: Record<string, unknown>
  image?: string | null
}

export interface ChargerConfigUpdate {
  name?: string
  vendor_name?: string
  model?: string
  serial_number?: string
  firmware_version?: string
  evse_count?: number
  connectors_per_evse?: number
  connector_types?: ConnectorType[]
  variable_store?: Record<string, unknown>
  image?: string | null
}

export interface BackofficeConfig {
  id: string
  name: string
  ws_url: string
  security_profile: number
  ca_cert_path: string | null
  created_at: string
  updated_at: string
}

export interface BackofficeConfigCreate {
  name: string
  ws_url: string
  security_profile?: number
  ca_cert_path?: string | null
}

export interface BackofficeConfigUpdate {
  name?: string
  ws_url?: string
  security_profile?: number
  ca_cert_path?: string | null
}

export interface Connection {
  id: string
  name: string
  station_id: string
  charger_config_id: string
  backoffice_config_id: string
  status: ConnectionStatus
  error_message: string | null
  connected_at: string | null
  disconnected_at: string | null
  created_at: string
}

export type ConnectionStatus = 'connecting' | 'connected' | 'disconnected' | 'error'

export interface ConnectionCreate {
  name: string
  station_id: string
  charger_config_id: string
  backoffice_config_id: string
  basic_auth_user?: string | null
  basic_auth_password?: string | null
  client_cert_path?: string | null
  client_key_path?: string | null
}

export interface ConnectionStatusResponse {
  id: string
  station_id: string
  ocpp_version: string
  connected: boolean
  booted: boolean
  evses: EVSEStatus[]
}

export interface EVSEStatus {
  evse_id: number
  status: string
  connectors: ConnectorStatus[]
  active_session?: SessionInfo
}

export interface ConnectorStatus {
  connector_id: number
  status: string
  type?: string
}

export interface SessionInfo {
  transaction_id: string
  id_token: string
  started_at: string
  power_kw: number
  energy_kwh: number
  soc: number
  duration_seconds: number
}

export interface Session {
  id: string
  connection_id: string
  station_id: string
  evse_id: number
  connector_id: number
  id_token: string
  id_token_type: string
  transaction_id: string
  status: 'active' | 'ended'
  stop_reason: string | null
  started_at: string
  ended_at: string | null
  energy_kwh: number
  created_at: string
}

export interface SessionStartRequest {
  evse_id: number
  id_token: string
  id_token_type?: string
  starting_soc?: number
}

export interface SessionStopRequest {
  evse_id: number
  stop_reason?: string
}

export interface Message {
  id: string
  direction: 'Inbox' | 'Outbox'
  action: string
  message_id: string
  payload: Record<string, unknown>
  raw: Record<string, unknown>
  timestamp: string
  session_id: string | null
}

export interface SendMessageRequest {
  action: string
  payload?: Record<string, unknown>
}

export interface FaultRequest {
  evse_id: number
  connector_id: number
  reason_code?: string
  duration_seconds?: number | null
}

export interface RecoverRequest {
  evse_id: number
  connector_id: number
}

export interface Preset {
  preset_id: string
  display_name: string
  vendor_name: string
  model: string
  firmware_version: string
  evse_count: number
  connectors_per_evse: number
  max_power_w: number
  connector_types: ConnectorType[]
  variable_store: PresetVariable[]
  image: string | null
}

export interface PresetVariable {
  component: string
  variable: string
  instance: string
  value: unknown
}

export interface TestConnectionResult {
  status: string
  latency_ms: number
}
