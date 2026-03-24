import { MessageCircle } from "lucide-react";

export function WhatsAppFAB() {
  const phone = process.env.NEXT_PUBLIC_WHATSAPP_NUMBER ?? "";
  if (!phone) return null;

  const url = `https://wa.me/${phone}?text=${encodeURIComponent("Olá! Preciso de ajuda com o checkout.")}`;

  return (
    <a
      href={url}
      target="_blank"
      rel="noopener noreferrer"
      aria-label="Fale conosco pelo WhatsApp"
      className="fixed bottom-6 right-6 z-50 flex size-14 items-center justify-center rounded-full bg-[#25D366] text-white shadow-lg transition-transform hover:scale-110 active:scale-95"
    >
      <MessageCircle className="size-6" />
    </a>
  );
}
