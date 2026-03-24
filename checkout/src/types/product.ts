export type Product = {
  id: string;
  name: string;
  slug: string;
  description: string;
  image_url: string;
  price_cash_cents: number;
  price_installment_total_cents: number;
  installments: number;
  payment_methods: string[];
  status: string;
  created_at: string;
  updated_at: string;
  created_by: string;
};

export type ProductsResponse = {
  products: Product[];
  pagination: {
    page: number;
    page_size: number;
    total: number;
    total_pages: number;
  };
};
