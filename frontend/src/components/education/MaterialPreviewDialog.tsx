type MaterialPreviewDialogProps = {
  open: boolean;
  title: string;
  fileType: string;
  previewUrl: string;
  onOpenChange: (open: boolean) => void;
};

function isValidPreviewUrl(value: string): boolean {
  if (!value) {
    return false;
  }

  try {
    const url = new URL(value);
    return url.protocol === "https:";
  } catch {
    return false;
  }
}

export function MaterialPreviewDialog({
  open,
  title,
  fileType,
  previewUrl,
  onOpenChange,
}: MaterialPreviewDialogProps) {
  if (!open) {
    return null;
  }

  const isPdf = fileType.toLowerCase() === "pdf";
  const isValidUrl = isValidPreviewUrl(previewUrl);

  return (
    <section className="space-y-3 rounded-xl border border-border/60 bg-card/30 p-4" aria-live="polite">
      <div className="flex items-center justify-between gap-2">
        <h3 className="text-data font-semibold">Preview - {title}</h3>
        <button
          type="button"
          className="text-caption text-muted-foreground underline underline-offset-2"
          onClick={() => onOpenChange(false)}
        >
          Fechar
        </button>
      </div>

      {!isPdf ? (
        <p className="text-data text-muted-foreground">Preview disponivel apenas para arquivos PDF.</p>
      ) : null}

      {isPdf && isValidUrl ? (
        <iframe
          src={previewUrl}
          title={`Preview - ${title}`}
          className="h-[420px] w-full rounded-md border border-border/60 bg-background"
          loading="lazy"
        />
      ) : null}

      {isPdf && !isValidUrl ? (
        <p className="text-data text-muted-foreground">Nao foi possivel carregar o preview deste material.</p>
      ) : null}
    </section>
  );
}
