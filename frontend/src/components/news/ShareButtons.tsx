"use client";

import { useCallback, useState } from "react";
import { Check, Link2, Linkedin } from "lucide-react";

interface ShareButtonsProps {
  title: string;
  macrotheme: string;
  year: number;
  month: number;
  day: number;
  slug: string;
}

function XIcon({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="currentColor"
      className={className}
      aria-hidden="true"
    >
      <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z" />
    </svg>
  );
}

function WhatsAppIcon({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="currentColor"
      className={className}
      aria-hidden="true"
    >
      <path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413z" />
    </svg>
  );
}

const BTN_CLASS =
  "flex items-center justify-center rounded-md p-1.5 transition-all duration-200 text-muted-foreground/30 hover:text-foreground/60 hover:bg-muted/20";

export function ShareButtons({
  title,
  macrotheme,
  year,
  month,
  day,
  slug,
}: ShareButtonsProps) {
  const [copied, setCopied] = useState(false);

  const publicUrl =
    typeof window !== "undefined"
      ? `${window.location.origin}/artigo/${macrotheme}/${year}/${month}/${day}/${slug}`
      : `/artigo/${macrotheme}/${year}/${month}/${day}/${slug}`;

  const handleCopy = useCallback(async () => {
    try {
      await navigator.clipboard.writeText(publicUrl);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Silently fail
    }
  }, [publicUrl]);

  const handleWhatsApp = useCallback(() => {
    const text = `${title} ${publicUrl}`;
    window.open(
      `https://wa.me/?text=${encodeURIComponent(text)}`,
      "_blank",
      "noopener,noreferrer",
    );
  }, [title, publicUrl]);

  const handleX = useCallback(() => {
    window.open(
      `https://twitter.com/intent/tweet?text=${encodeURIComponent(title)}&url=${encodeURIComponent(publicUrl)}`,
      "_blank",
      "noopener,noreferrer",
    );
  }, [title, publicUrl]);

  const handleLinkedIn = useCallback(() => {
    window.open(
      `https://www.linkedin.com/sharing/share-offsite/?url=${encodeURIComponent(publicUrl)}`,
      "_blank",
      "noopener,noreferrer",
    );
  }, [publicUrl]);

  return (
    <div className="flex items-center gap-0.5">
      <button
        type="button"
        onClick={handleCopy}
        className={BTN_CLASS}
        title={copied ? "Link copiado!" : "Copiar link"}
        aria-label={copied ? "Link copiado!" : "Copiar link do artigo"}
      >
        {copied ? (
          <Check className="size-3.5 text-profit" />
        ) : (
          <Link2 className="size-3.5" />
        )}
      </button>

      <button
        type="button"
        onClick={handleWhatsApp}
        className={BTN_CLASS}
        title="Compartilhar no WhatsApp"
        aria-label="Compartilhar no WhatsApp"
      >
        <WhatsAppIcon className="size-3.5" />
      </button>

      <button
        type="button"
        onClick={handleX}
        className={BTN_CLASS}
        title="Compartilhar no X"
        aria-label="Compartilhar no X (Twitter)"
      >
        <XIcon className="size-3.5" />
      </button>

      <button
        type="button"
        onClick={handleLinkedIn}
        className={BTN_CLASS}
        title="Compartilhar no LinkedIn"
        aria-label="Compartilhar no LinkedIn"
      >
        <Linkedin className="size-3.5" />
      </button>
    </div>
  );
}
