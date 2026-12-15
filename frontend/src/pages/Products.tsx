import type { ReactNode } from "react";
import { useLoaderData } from "react-router-dom";

import ProductImage from "~/components/ProductImage";
import type { Product } from "~/services/productService";

// "120.00" -> "120 cm"
function measure(value: string | number | null, unit: string) {
  return value === null ? null : `${Number(value)} ${unit}`;
}

// Missing values show a dash, but 0 stays 0
function display(value: ReactNode) {
  return value === null || value === "" ? "—" : value;
}

// To add a column, add a line here
const columns: { label: string; render: (p: Product) => ReactNode }[] = [
  {
    label: "Name",
    render: (p) => (
      <div className="flex items-center gap-3">
        <ProductImage product={p} className="w-20 shrink-0 rounded" />
        {p.name}
      </div>
    ),
  },
  { label: "SKU", render: (p) => p.sku },
  { label: "Price", render: (p) => `${p.price} ${p.currency}` },
  { label: "Stock", render: (p) => p.stock_quantity },
  { label: "Status", render: (p) => p.status },
  { label: "Category", render: (p) => p.category },
  { label: "Sub-category", render: (p) => p.sub_category },
  { label: "Room", render: (p) => p.room_type },
  { label: "Style", render: (p) => p.style },
  { label: "Brand", render: (p) => p.brand },
  { label: "Width", render: (p) => measure(p.width_cm, "cm") },
  { label: "Depth", render: (p) => measure(p.depth_cm, "cm") },
  { label: "Height", render: (p) => measure(p.height_cm, "cm") },
  { label: "Seat height", render: (p) => measure(p.seat_height_cm, "cm") },
  { label: "Weight", render: (p) => measure(p.weight_kg, "kg") },
  { label: "Max load", render: (p) => measure(p.max_load_kg, "kg") },
  { label: "Material", render: (p) => p.primary_material },
  { label: "2nd material", render: (p) => p.secondary_material },
  { label: "Upholstery", render: (p) => p.upholstery_material },
  { label: "Finish", render: (p) => p.finish },
  { label: "Color", render: (p) => p.color_name },
  { label: "Color family", render: (p) => p.color_family },
  { label: "Seats", render: (p) => p.seating_capacity },
  { label: "Usage", render: (p) => p.indoor_outdoor },
  { label: "Assembly", render: (p) => (p.assembly_required ? "Yes" : "No") },
  {
    label: "Assembly time",
    render: (p) => measure(p.estimated_assembly_minutes, "min"),
  },
  {
    label: "Instructions",
    render: (p) =>
      p.instructions_url && (
        <a
          href={p.instructions_url}
          target="_blank"
          rel="noreferrer"
          className="text-blue-600 underline"
        >
          PDF
        </a>
      ),
  },
  { label: "Warranty", render: (p) => measure(p.warranty_months, "months") },
  { label: "Lead time", render: (p) => measure(p.lead_time_days, "days") },
  { label: "Short description", render: (p) => p.short_description },
  { label: "Long description", render: (p) => p.long_description },
  { label: "Care", render: (p) => p.care_instructions },
];

export default function ProductsPage() {
  const products = useLoaderData() as Product[];

  return (
    <div className="flex h-full flex-col gap-4">
      <h1 className="text-xl font-bold">Products ({products.length})</h1>

      <div className="min-h-0 overflow-auto border border-gray-200">
        <table className="text-left text-sm whitespace-nowrap">
          <thead className="sticky top-0 z-10 bg-gray-100">
            <tr>
              {columns.map(({ label }) => (
                <th
                  key={label}
                  className="px-4 py-2 first:sticky first:left-0 first:bg-gray-100"
                >
                  {label}
                </th>
              ))}
            </tr>
          </thead>

          <tbody>
            {products.map((p) => (
              <tr key={p.uuid} className="border-t border-gray-200">
                {columns.map(({ label, render }) => (
                  <td
                    key={label}
                    className="px-4 py-2 first:sticky first:left-0 first:bg-white first:font-medium"
                  >
                    {display(render(p))}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
