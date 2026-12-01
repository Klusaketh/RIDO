export type VehicleStatus = 'Available' | 'Rented' | 'Under Maintenance'
export type VehicleType = 'Hatchback' | 'Sedan' | 'SUV' | 'MUV' | 'Bike' | 'Scooter' | 'Luxury'
export const VEHICLE_TYPES: VehicleType[] = ['Hatchback', 'Sedan', 'SUV', 'MUV', 'Bike', 'Scooter', 'Luxury']

export interface Vehicle {
  vehicle_id: number; plate_number: string; model: string; brand: string; type: VehicleType; rental_rate: number
  transmission: 'Manual' | 'Automatic'; seating_capacity: number; fuel_type: string; current_status: VehicleStatus
  last_service_date: string | null; next_service_due: string | null
  available?: boolean; estimated_total?: number
}
export interface Customer {
  customer_id: number; name: string; email: string; phone: string; driver_license: string; address: string
  created_at: string; rental_count?: number; total_billed?: number
}
export type RentalStatus = 'reserved' | 'ongoing' | 'completed' | 'cancelled'
export interface Rental {
  rental_id: number; customer_id: number; vehicle_id: number; rental_date: string; return_date: string
  actual_return_date: string | null; total_amount: number; late_fee: number; status: RentalStatus
  damage_reported: boolean; damage_notes: string | null; customer_name: string; vehicle_model: string
  vehicle_brand: string; plate_number: string; vehicle_type: string; rental_rate: number; days: number; paid_amount: number
}
export interface Payment {
  payment_id: number; rental_id: number; amount: number; payment_date: string; payment_method: 'Cash' | 'Card' | 'UPI'
  payment_status: string; transaction_ref: string | null; customer_name: string; vehicle_model: string
}
export interface MaintenanceRecord {
  maintenance_id: number; vehicle_id: number; service_date: string; description: string; cost: number
  status: 'scheduled' | 'in_progress' | 'completed'; issue_type: 'service' | 'repair' | 'damage'
  vehicle_model: string; plate_number: string
}
export interface Summary {
  total_vehicles: number; available_vehicles: number; rented_vehicles: number; maintenance_vehicles: number
  active_rentals: number; reserved_rentals: number; completed_rentals: number; cancelled_rentals: number
  total_customers: number; total_revenue: number; outstanding_amount: number; total_maintenance_cost: number
}
export interface Dashboard {
  summary: Summary
  revenue_trend: { month: string; label: string; revenue: number; bookings: number }[]
  rentals_by_type: { type: string; rentals: number; revenue: number }[]
  recent_rentals: Rental[]
  service_alerts: { vehicle_id: number; brand: string; model: string; plate_number: string; last_service_date: string | null; next_service_due: string | null; days_overdue: number | null }[]
}
export interface Invoice {
  invoice_number: string; issued_on: string; rental: Rental; customer: Customer; vehicle: Vehicle
  items: { description: string; quantity: number; unit_price: number; amount: number }[]
  total: number; paid: number; balance: number; payments: Payment[]; note: string
}

// ---- AI
export type AiMode = 'llm' | 'rule_based'
export interface SearchResponse {
  query: string; mode: AiMode; filters: Record<string, string | number | null>
  resolved_dates: { from: string; to: string; days: number }; count: number; results: Vehicle[]; notes: string[]
}
export interface Recommendation {
  vehicle: Pick<Vehicle, 'vehicle_id' | 'brand' | 'model' | 'type' | 'rental_rate' | 'transmission' | 'seating_capacity' | 'fuel_type' | 'plate_number'>
  match_score: number; score_breakdown: Record<string, number>; max_scores: Record<string, number>
  estimated_total: number; days: number; available: boolean; date_from: string; date_to: string; explanation: string
}
export interface RecommendationResponse {
  mode: AiMode; method: string; considered: number; date_from: string; date_to: string; results: Recommendation[]; note: string | null
}
export interface PricingItem {
  vehicle_id: number; vehicle: string; type: string; plate_number: string; current_rate: number; suggested_rate: number
  pct_change: number; action: 'increase' | 'decrease' | 'hold'; reasoning: string
  confidence: { level: 'low' | 'medium' | 'high'; basis: string }
  signals: { utilisation_30d: number; category_utilisation_30d: number; category_demand_trend_pct: number; bookings_90d: number; category_median_rate: number }
  quote?: { days: number; at_current_rate: number; at_suggested_rate: number; note: string | null }
}
export interface PricingResponse { mode: AiMode; method: string; cap_pct: number; data_quality: { history_days: number; note: string }; results: PricingItem[] }
export interface BookingDraft {
  draft: true; vehicle_id: number; vehicle: string; date_from: string; date_to: string; days: number
  rate_per_day: number; estimated_total: number; status: string
}
export interface ChatReply {
  mode: AiMode; reply: string; notice?: string; booking_draft: BookingDraft | null
  vehicles: { vehicle_id: number; name: string; type: string; seats: number; transmission: string; rate_per_day: number; estimated_total: number; match_score?: number }[]
}
export interface MaintenanceRisk {
  vehicle_id: number; vehicle: string; plate_number: string; last_service_date: string | null; next_service_due: string | null
  risk_level: 'low' | 'medium' | 'high'; reasons: string[]; suggested_inspection_date: string
}
export interface InsightsResponse {
  mode: AiMode; generated_at: string; disclaimer: string
  report: { summary: string; insights: { title: string; detail: string; type: 'positive' | 'warning' | 'info' }[]; recommendations: string[] }
  aggregates: {
    revenue_trend: Dashboard['revenue_trend']; most_rented_vehicles: { vehicle_id: number; brand: string; model: string; rentals: number; revenue: number }[]
    underutilised_vehicles: { vehicle: string; type: string; utilisation_90d: number; rate: number }[]
    utilisation_by_type: { type: string; avg_utilisation_90d: number; vehicles: number }[]
    maintenance_cost_by_month: { label: string; cost: number }[]; maintenance_risk: MaintenanceRisk[]
    outlook: { sufficient_data: boolean; note?: string; method?: string; expected_bookings_next_month?: number; expected_revenue_next_month?: number
      demand_by_category?: { type: string; share_pct: number }[]; accuracy?: string; months_of_history: number }
  }
}
