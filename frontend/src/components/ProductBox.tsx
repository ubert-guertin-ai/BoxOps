import ProductImage from "~/components/ProductImage";
import type { Product } from "~/services/productService";

interface ProductBoxProps {
  products: Product[];
  disabled: boolean;
  onSelect: (product: Product) => void;
  onReject: (answer: string) => void;
}

const rejectText = "Je ne suis pas satisfait de ces choix.";

function dimensions({ width_cm, depth_cm, height_cm }: Product) {
  const sizes = [width_cm, depth_cm, height_cm];
  if (sizes.includes(null)) return null;
  return `${sizes.map(Number).join(" × ")} cm`;
}

export default function ProductBox({ products, disabled, onSelect, onReject }: ProductBoxProps) {
  return (
    <div className="grid gap-2 sm:grid-cols-2">
      {products.map((p) => (
        <div
          key={p.uuid}
          className="flex flex-col gap-1 rounded-lg border border-gray-200 p-4 text-sm"
        >
          <ProductImage product={p} className="mb-2 w-full rounded-md" />
          <div className="flex justify-between gap-2 text-base font-medium">
            <span>{p.name}</span>
            <span className="whitespace-nowrap">
              {p.price} {p.currency}
            </span>
          </div>
          <p className="text-gray-600">{p.short_description}</p>
          <p className="text-gray-600">{dimensions(p)}</p>
          <button
            type="button"
            disabled={disabled}
            aria-label={`Choose ${p.name}`}
            onClick={() => onSelect(p)}
            className="mt-auto rounded-lg border border-blue-600 px-4 py-1 text-blue-600 hover:bg-blue-50 disabled:pointer-events-none disabled:opacity-50"
          >
            Choisir
          </button>
        </div>
      ))}

      <button
        type="button"
        disabled={disabled}
        onClick={() => onReject(rejectText)}
        className="rounded-lg border border-gray-300 px-4 py-2 text-sm text-gray-600 transition-colors duration-300 hover:border-red-300 hover:bg-red-100 hover:text-red-700 disabled:pointer-events-none disabled:opacity-50 sm:col-span-full"
      >
        {rejectText}
      </button>
    </div>
  );
}
