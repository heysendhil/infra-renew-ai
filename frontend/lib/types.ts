// TypeScript types mirroring the backend's Pydantic API schemas
// (backend/app/schemas/*.py). Every field here is real API contract,
// never invented - if the backend schema does not have a field, this
// file does not add one.

export type AssetCategory =
  | "backup_appliance"
  | "storage_array"
  | "san"
  | "nas"
  | "backup_software"
  | "cloud_storage"
  | "other_infrastructure";

export type Environment =
  | "production"
  | "non_production"
  | "staging"
  | "development"
  | "test"
  | "disaster_recovery";

export type LifecycleStatus =
  | "planned"
  | "active"
  | "end_of_life"
  | "end_of_support"
  | "retired"
  | "decommissioned";

export interface Asset {
  id: string;
  name: string;
  category: AssetCategory;
  description: string | null;
  vendor: string;
  model: string | null;
  serial_number: string | null;
  environment: Environment;
  location: string | null;
  business_owner: string | null;
  purchase_date: string | null;
  installation_date: string | null;
  support_start_date: string | null;
  support_end_date: string | null;
  lifecycle_status: LifecycleStatus;
  capacity_total: number | null;
  capacity_unit: string | null;
  capacity_usable: number | null;
  capacity_utilized: number | null;
  purchase_cost: number | null;
  annual_support_cost: number | null;
  currency: string | null;
  active_status: "active" | "inactive";
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface Contract {
  id: string;
  contract_number: string | null;
  name: string;
  contract_type: string;
  asset_id: string;
  vendor_name: string;
  vendor_contract_reference: string | null;
  start_date: string | null;
  end_date: string | null;
  renewal_date: string | null;
  notice_period_days: number | null;
  auto_renewal: boolean;
  status: string;
  contract_value: number | null;
  recurring_cost: number | null;
  currency: string | null;
  payment_frequency: string | null;
  owner_team: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface VendorSummary {
  vendor_name: string;
  asset_count: number;
  contract_count: number;
  asset_categories: string[];
  evidence_available: boolean;
}

export interface UpcomingRenewal {
  contract_id: string;
  asset_id: string;
  vendor_name: string;
  end_date: string;
  days_to_expiry: number;
  renewal_window: string;
}

export interface DashboardSummary {
  total_assets: number;
  upcoming_renewals_count: number;
  renewals_within_30_days: number;
  renewals_within_90_days: number;
  high_risk_count: number | null;
  high_risk_evidence_available: boolean;
  estimated_renewal_spend: Record<string, number>;
  estimated_renewal_spend_evidence_available: boolean;
}

export type InvestigationStatus = "pending" | "running" | "completed" | "failed";

// The Flow's final_result shape (backend/app/flow/infra_renew_flow.py) -
// deliberately typed loosely (unknown/optional) rather than
// re-declaring every nested Risk/Cost field, since this file mirrors
// only the API's outer contract, not the Tools' internal payload
// shapes (which are already covered by the backend's own tests).
export interface RiskFactors {
  asset_context: Record<string, unknown>;
  business_criticality: Record<string, unknown>;
  lifecycle: Record<string, unknown>;
  capacity: Record<string, unknown>;
  contract: Record<string, unknown>;
  renewal_timing: Record<string, unknown>;
  vendor_state: Record<string, unknown>;
  policy: Record<string, unknown>;
}

export interface RenewalRecommendation {
  asset_id: string;
  found: boolean;
  asset: Record<string, unknown>;
  current_state: Record<string, unknown>;
  contract_state: Record<string, unknown>;
  risk: RiskFactors;
  evidence: {
    risk_missing_evidence_factors: string[];
    cost_missing_options: string[];
    policy_sources: string[];
    conflicting_evidence_detected: boolean;
    vendor_evidence_available: boolean;
  };
  options: string[];
  cost_analysis: Record<string, { total_cost: number | null; assumptions: string[]; evidence_available: boolean }>;
  assumptions: string[];
  recommended_next_action: string | null;
  human_approval_required: true;
}

export interface VendorCommunicationDraft {
  asset_id: string;
  found: boolean;
  message_type: string;
  vendor_name: string;
  contract_id: string | null;
  subject: string;
  body: string;
  evidence_available: boolean;
  status: "DRAFT — HUMAN REVIEW REQUIRED";
}

export interface InvestigationResult {
  asset_id: string;
  stopped_at: string | null;
  validation_error: string | null;
  load_error: string | null;
  crew_built: boolean;
  crew_kicked_off: boolean;
  crew_execution_failed: boolean;
  crew_error: string | null;
  recommendation: RenewalRecommendation | null;
  communication_draft: VendorCommunicationDraft | null;
  missing_evidence_factors: string[];
  conflicting_evidence_detected: boolean;
  human_approval_required: true;
}

export interface InvestigationStatusResponse {
  job_id: string;
  status: InvestigationStatus;
  asset_id: string;
  created_at: string;
  completed_at: string | null;
  result: InvestigationResult | null;
  error: string | null;
}

export interface InvestigationAccepted {
  job_id: string;
  status: InvestigationStatus;
}

export type ApprovalAction = "approved" | "rejected";

export interface ApprovalActionResponse {
  recommendation_id: string;
  action: ApprovalAction;
  actor: string | null;
  comment: string | null;
  recorded_at: string;
  human_approval_required: true;
  real_transaction_executed: false;
}
