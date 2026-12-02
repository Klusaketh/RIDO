// Mirrors backend/app/schemas/*.py. Keep in sync when the API changes.

export const VEHICLE_TYPES = ["Hatchback", "Sedan", "SUV", "MUV", "Bike", "Scooter", "Luxury"] as const;
export const TRANSMISSIONS = ["Manual", "Automatic"] as const;
export const FUEL_TYPES = ["Petrol", "Diesel", "CNG", "Electric", "Hybrid"] as const;
export const VEHICLE_STATUSES = ["Available", "Rented", "Under Maintenance"] as const;
export const RENTAL_STATUSES = ["reserved", "ongoing", "completed", "cancelled"] as const;
export const PAYMENT_METHODS = ["Cash", "Card", "UPI"] as const;
export const MAINTENANCE_STATUSES = ["scheduled", "in_progress", "completed"] as const;
export const ISSUE_TYPES = ["service", "repair", "damage"] as const;

export type VehicleType = (typeof VEHICLE_TYPES)[number];
export type Transmission = (typeof TRANSMISSIONS)[number];
export type FuelType = (typeof FUEL_TYPES)[number];
export type VehicleStatus = (typeof VEHICLE_STATUSES)[number];
export type RentalStatus = (typeof RENTAL_STATUSES)[number];
export type PaymentMethod = (typeof PAYMENT_METHODS)[number];
export type PaymentStatus = "paid" | "pending" | "refunded";
export type MaintenanceStatus = (typeof MAINTENANCE_STATUSES)[number];
export type IssueType = (typeof ISSUE_TYPES)[number];
export type AIMode = "ai" | "rule_based";

export interface Calculation {
  daily_rate: number;
  days: number;
  total_amount: number;
  formula: string;
  late_fee_per_day?: number | null;
}

export interface Vehicle {
  vehicle_id: number;
  plate_number: string;
  model: string;
  brand: string;
  type: VehicleType;
  rental_rate: number;
  transmission: Transmission;
  seating_capacity: number;
  fuel_type: FuelType;
  availability_status: VehicleStatus;
  last_service_date: string | null;
  next_service_due: string | null;
  created_at: string;
  total_rentals: number | null;
  /** Only when the list is filtered by dates. */
  estimate?: Calculation | null;
}

export type VehicleInput = Omit<Vehicle, "vehicle_id" | "availability_status" | "created_at" | "total_rentals" | "estimate">;

export interface Customer {
  customer_id: number;
  name: string;
  email: string;
  phone: string;
  driver_license: string;
  address: string | null;
  created_at: string;
  total_rentals: number | null;
  total_spent: number | null;
}

export type CustomerInput = Pick<Customer, "name" | "email" | "phone" | "driver_license" | "address">;

export interface Rental {
  rental_id: number;
  customer_id: number;
  vehicle_id: number;
  customer_name: string;
  vehicle_model: string;
  vehicle_brand: string;
  plate_number: string;
  vehicle_type: string;
  rental_date: string;
  return_date: string;
  actual_return_date: string | null;
  total_amount: number;
  late_fee: number;
  status: RentalStatus;
  damage_reported: boolean;
  damage_notes: string | null;
  created_at: string;
  amount_paid: number;
  balance_due: number;
  is_overdue: boolean;
}

export type Role = "admin" | "customer";
export interface TokenResponse { access_token: string; expires_in: number; email: string; role: Role; name: string | null }

/** Customer portal: a vehicle that is free for the chosen dates, with its total price. */
export interface PortalVehicle {
  vehicle_id: number; brand: string; model: string; type: VehicleType; rental_rate: number;
  transmission: Transmission; seating_capacity: number; fuel_type: FuelType; estimate: Calculation;
  /** 1 = most rented among the vehicles free for these dates. */
  popularity_rank?: number | null;
}

export interface Conflict {
  kind: "rental" | "maintenance";
  id: number;
  from: string;
  to: string;
  status: string;
  description?: string;
}

export interface Quote extends Calculation {
  available: boolean;
  conflicts: Conflict[];
}

export interface ReturnResult {
  rental: Rental;
  days_late: number;
  late_fee: number;
  vehicle_status: VehicleStatus;
  damage_maintenance_id: number | null;
}

export interface Payment {
  payment_id: number;
  rental_id: number;
  amount: number;
  payment_date: string;
  payment_method: PaymentMethod;
  payment_status: PaymentStatus;
  transaction_ref: string;
  customer_name: string | null;
  vehicle_model: string | null;
  simulated: boolean;
}

export interface Maintenance {
  maintenance_id: number;
  vehicle_id: number;
  service_date: string;
  completion_date: string | null;
  description: string;
  cost: number;
  status: MaintenanceStatus;
  issue_type: IssueType;
  created_at: string;
  vehicle_model: string | null;
  plate_number: string | null;
}

export type MaintenanceInput = Pick<
  Maintenance,
  "vehicle_id" | "service_date" | "completion_date" | "description" | "cost" | "status" | "issue_type"
>;

export interface Invoice {
  invoice_number: string;
  issued_on: string;
  status: RentalStatus;
  rental: { rental_id: number; rental_date: string; return_date: string; actual_return_date: string | null; days: number };
  customer: { customer_id: number; name: string; email: string; phone: string; address: string | null };
  vehicle: { vehicle_id: number; brand: string; model: string; plate_number: string; type: string };
  line_items: { description: string; quantity: number; unit: string; unit_price: number; amount: number }[];
  total: number;
  amount_paid: number;
  balance_due: number;
  payments: { payment_id: number; amount: number; method: string; status: string; date: string; transaction_ref: string }[];
  note: string;
}

// ------------------------------------------------------------------ reports
export interface Summary {
  total_vehicles: number;
  available_vehicles: number;
  under_maintenance: number;
  active_rentals: number;
  overdue_rentals: number;
  upcoming_reservations: number;
  completed_rentals: number;
  cancelled_rentals: number;
  total_customers: number;
  total_revenue: number;
  revenue_this_month: number;
  outstanding_amount: number;
  maintenance_spend: number;
}

export interface TrendPoint { month: string; revenue: number; rentals: number }
export interface ServiceDue {
  vehicle_id: number; brand: string; model: string; plate_number: string; type: string;
  last_service_date: string | null; next_service_due: string; days_left: number;
}

export interface ActivityEvent {
  kind: "booked" | "returned" | "paid" | "maintenance"; ref: number; at: string; who: string; vehicle: string; amount: number | null;
}

export interface Dashboard {
  summary: Summary;
  revenue_trend: TrendPoint[];
  rentals_by_type: { type: string; rentals: number; revenue: number; fleet_size: number }[];
  payment_methods: { method: string; count: number; amount: number }[];
  recent_bookings: (Rental & { daily_rate: number })[];
  service_due: ServiceDue[];
  most_rented: MostRented[];
  recent_activity: ActivityEvent[];
  as_of: string;
}

export interface MostRented {
  vehicle_id: number; brand: string; model: string; plate_number: string; type: string;
  rental_rate: number; rentals: number; revenue: number; days_booked: number;
}
export interface TopCustomer {
  customer_id: number; name: string; email: string; rentals: number; total_spent: number; last_rental: string;
}
export interface MaintenanceCosts {
  by_month: { month: string; cost: number; jobs: number }[];
  by_issue_type: { issue_type: IssueType; cost: number; jobs: number }[];
  top_vehicles: { vehicle_id: number; brand: string; model: string; plate_number: string; cost: number; jobs: number }[];
}

// ----------------------------------------------------------------------- AI
export interface AIStatus {
  provider: string; model: string; configured: boolean; last_success: string | null; last_error: string | null;
}
export interface Health {
  status: "ok" | "degraded"; database: "up" | "down"; today: string;
  ai: { configured: boolean; model: string; mode: AIMode };
}

export interface VehicleCard {
  vehicle_id: number; name: string; type: string; plate_number: string; seats: number;
  transmission: string; fuel_type: string; rental_rate: number; estimate?: Calculation | null;
}
export interface BookingDraft {
  vehicle: VehicleCard; customer_id: number | null; rental_date: string; return_date: string;
  calculation: Calculation; status: string;
}
export interface ChatMessage { role: "user" | "assistant"; content: string }
export interface ChatResponse {
  reply: string; mode: AIMode;
  tool_calls: { name: string; args: Record<string, unknown>; ok: boolean }[];
  vehicles: VehicleCard[]; draft: BookingDraft | null;
}

export interface SearchResponse {
  query: string; mode: AIMode; filters: Record<string, unknown>;
  period: { start: string; end: string; label: string };
  interpretation: string; count: number;
  /** plate_number is absent in the customer portal. */
  results: (PortalVehicle & { plate_number?: string })[];
}

export interface RecommendationItem {
  vehicle: Omit<PortalVehicle, "estimate">; match_score: number; breakdown: Record<string, number>;
  estimate: Calculation; availability: string; explanation: string;
}
export interface RecommendationResponse {
  mode: AIMode; period: { start: string; end: string }; recommendations: RecommendationItem[];
  summary: string; criteria: Record<string, number>; considered?: number;
}

export interface PricingResult {
  vehicle_id: number; name: string; plate_number: string; type: string;
  current_price: number; suggested_price: number; difference_pct: number;
  utilisation_30d: number; utilisation_90d: number; category_utilisation_90d: number;
  category_median_price: number; bookings_30d: number; bookings_90d: number; demand_trend_pct: number;
  factors: { adjustment_pct: number; reason: string }[]; notes: string[];
  confidence: "high" | "medium" | "low"; data_quality: string; reasoning: string;
}
export interface PricingResponse { mode: AIMode; as_of: string; results: PricingResult[]; method: string }

export interface BusinessInsights {
  mode: AIMode; generated_at: string; summary: string; disclaimer: string;
  insights: { title: string; detail: string; category: string; severity: "positive" | "neutral" | "warning" }[];
  recommendations: { action: string; rationale: string; priority: "high" | "medium" | "low" }[];
  metrics: Record<string, number | null>;
  revenue_trend: TrendPoint[];
  underutilised: { vehicle_id: number; name: string; type: string; plate_number: string; utilisation_90d_pct: number; rental_rate: number }[];
}

export interface SystemSettings {
  timezone: string; currency: string; late_fee_multiplier: number; jwt_expire_minutes: number;
  ai: AIStatus; cors_origins: string[]; payments: string; architecture: string[];
}
