const BASE_URL = process.env.NEXT_PUBLIC_APP_URL ?? "http://localhost:3000";
const LOGO_URL = `${BASE_URL}/open-capital-mark.png`;

type ArticleForJsonLd = {
  title: string;
  published_at: string;
  thumbnail: string | null;
  paragraphs: { text: string }[];
};

export function buildArticleJsonLd(article: ArticleForJsonLd, canonicalUrl: string) {
  const articleBodyText = article.paragraphs
    .map((p) => p.text)
    .join(" ")
    .slice(0, 5000);

  const description = article.paragraphs[0]?.text?.slice(0, 160) ?? article.title;

  return {
    "@context": "https://schema.org",
    "@type": "NewsArticle",
    headline: article.title,
    description,
    image: article.thumbnail ?? LOGO_URL,
    datePublished: article.published_at,
    author: {
      "@type": "Organization",
      name: "OpenCapital",
    },
    publisher: {
      "@type": "Organization",
      name: "OpenCapital",
      logo: {
        "@type": "ImageObject",
        url: LOGO_URL,
      },
    },
    mainEntityOfPage: {
      "@type": "WebPage",
      "@id": canonicalUrl,
    },
    articleBody: articleBodyText,
  };
}
