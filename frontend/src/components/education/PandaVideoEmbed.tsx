function isValidPandaEmbedUrl(value: string): boolean {
  if (!value) {
    return false;
  }

  try {
    const url = new URL(value);
    if (url.protocol !== "https:") {
      return false;
    }
    return url.hostname.includes("pandavideo.com");
  } catch {
    return false;
  }
}

type PandaVideoEmbedProps = {
  title: string;
  embedUrl: string;
};

export function PandaVideoEmbed({ title, embedUrl }: PandaVideoEmbedProps) {
  if (!isValidPandaEmbedUrl(embedUrl)) {
    return (
      <div className="rounded-xl border border-border/60 bg-muted/40 p-6">
        <p className="text-data text-muted-foreground">Player indisponivel para este video no momento.</p>
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-xl border border-border/60 bg-black">
      <iframe
        src={embedUrl}
        title={`Player Panda Video - ${title}`}
        className="aspect-video w-full"
        allow="autoplay; fullscreen; picture-in-picture"
        loading="lazy"
      />
    </div>
  );
}
