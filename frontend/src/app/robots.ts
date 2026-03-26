import type { MetadataRoute } from "next";

export default function robots(): MetadataRoute.Robots {
  const baseUrl = process.env.NEXT_PUBLIC_APP_URL ?? "http://localhost:3000";

  return {
    rules: [
      {
        userAgent: "*",
        allow: ["/", "/artigo/", "/faq/"],
        disallow: [
          "/news/",
          "/dashboard/",
          "/agents/",
          "/profile/",
          "/education/",
          "/investments/",
          "/admin/",
          "/onboarding/",
          "/login",
          "/forgot-password",
          "/reset-password",
          "/renovacao",
          "/checkout/",
        ],
      },
    ],
    sitemap: `${baseUrl}/sitemap.xml`,
  };
}
