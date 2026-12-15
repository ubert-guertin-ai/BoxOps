import { BASE_URL } from "~/services/api";
import type { Product } from "~/services/productService";

interface ProductImageProps {
  product: Product;
  className?: string;
}

// The backend draws the image. The version makes the browser reload it when the product changes.
export default function ProductImage({ product, className = "" }: ProductImageProps) {
  const version = encodeURIComponent(product.updated_at);

  return (
    <img
      src={`${BASE_URL}/products/${product.uuid}/image/?v=${version}`}
      alt="" // the name is always written next to it
      width={400}
      height={300}
      loading="lazy"
      className={`aspect-4/3 ${className}`}
    />
  );
}
