import { BASE_URL } from "./api";

export interface Product {
  uuid: string;
  sku: string;
  name: string;
  slug: string;
  category: string;
  sub_category: string;
  style: string;
  brand: string;
  room_type: string;
  short_description: string;
  long_description: string;

  // Decimals are sent as strings by the API
  width_cm: string | null;
  depth_cm: string | null;
  height_cm: string | null;
  seat_height_cm: string | null;
  weight_kg: string | null;
  max_load_kg: string | null;

  primary_material: string;
  secondary_material: string;
  finish: string;
  color_name: string;
  color_family: string;
  upholstery_material: string;

  assembly_required: boolean;
  estimated_assembly_minutes: number | null;
  instructions_url: string;
  seating_capacity: number | null;
  indoor_outdoor: "indoor" | "outdoor" | "both";
  care_instructions: string;
  warranty_months: number | null;

  price: string;
  currency: string;
  stock_quantity: number;
  lead_time_days: number;
  status: "draft" | "active" | "discontinued";

  created_at: string;
  updated_at: string;
}

export default class ProductServices {
  static async getAll(): Promise<Product[]> {
    const res = await fetch(`${BASE_URL}/products/`);

    if (!res.ok) {
      throw new Error(`Error: ${res.status}`);
    }

    return res.json();
  }
}
