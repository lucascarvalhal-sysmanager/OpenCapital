/**
 * Pagar.me checkout transparente — encryption key init.
 *
 * The encryption key is used client-side to tokenize card data
 * before sending to the backend. No card data touches our servers.
 */
export const PAGARME_ENCRYPTION_KEY =
  process.env.NEXT_PUBLIC_PAGARME_ENCRYPTION_KEY ?? "";
