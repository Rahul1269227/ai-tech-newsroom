import Link from "next/link";
import { notFound } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

export const dynamic = "force-dynamic";

type ArticleDetail = {
  id: string;
  title: string;
  excerpt?: string | null;
  category: string;
  word_count?: number | null;
  published_at?: string | null;
  readability_score?: number | null;
  seo_score?: number | null;
  featured_image?: string | null;
  content?: string | null;
};

// Fetch article by slug
async function getArticle(slug: string): Promise<ArticleDetail | null> {
  try {
    const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://backend:8000';
    const res = await fetch(`${apiUrl}/api/articles/slug/${slug}`, {
      next: { revalidate: 60 },
      cache: 'no-store',
    });

    if (!res.ok) {
      console.error('Failed to fetch article:', res.status);
      return null;
    }

    const article = await res.json();
    return article;
  } catch (error) {
    console.error('Error fetching article:', error);
    return null;
  }
}

// Calculate read time
function calculateReadTime(wordCount: number) {
  const wordsPerMinute = 200;
  const minutes = Math.ceil(wordCount / wordsPerMinute);
  return `${minutes} min read`;
}

export default async function ArticlePage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const article = await getArticle(slug);

  if (!article) {
    notFound();
  }

  const readTime = calculateReadTime(article.word_count || 50);
  const publishedDate = article.published_at
    ? new Date(article.published_at).toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'long',
        day: 'numeric',
      })
    : 'Draft';

  return (
    <div className="min-h-screen bg-gradient-to-b from-background to-background/95 text-foreground">
      {/* Header */}
      <header className="border-b border-border backdrop-blur-sm sticky top-0 z-50 bg-background/80">
        <div className="container mx-auto px-4 py-4 flex items-center justify-between">
          <Link href="/" className="text-2xl font-bold bg-gradient-to-r from-cyan-400 to-blue-500 bg-clip-text text-transparent">
            AI Tech Newsroom
          </Link>
          <nav className="flex items-center gap-4">
            <Link href="/" className="hover:text-cyan-400 transition-colors">
              Home
            </Link>
            <Link href="/articles" className="hover:text-cyan-400 transition-colors">
              Articles
            </Link>
          </nav>
        </div>
      </header>

      {/* Article Content */}
      <article className="container mx-auto px-4 py-12 max-w-4xl">
        {/* Article Header */}
        <div className="mb-8">
          <Link href="/" className="text-cyan-400 hover:text-cyan-300 transition-colors text-sm mb-4 inline-block">
            ← Back to Home
          </Link>

          <div className="flex items-center gap-3 mb-4">
            <Badge className="bg-cyan-500/20 text-cyan-400 border-cyan-500/50">
              {article.category}
            </Badge>
            <span className="text-sm text-muted-foreground">{readTime}</span>
            <span className="text-sm text-muted-foreground">•</span>
            <span className="text-sm text-muted-foreground">{publishedDate}</span>
          </div>

          <h1 className="text-4xl md:text-5xl font-bold mb-6 leading-tight">
            {article.title}
          </h1>

          {article.excerpt && (
            <p className="text-xl text-muted-foreground mb-8">
              {article.excerpt}
            </p>
          )}

          {/* Metadata */}
          <div className="flex items-center gap-6 text-sm text-muted-foreground pb-8 border-b border-border">
            {article.readability_score && (
              <div>
                <span className="font-semibold">Readability:</span> {article.readability_score.toFixed(1)}
              </div>
            )}
            {article.seo_score && (
              <div>
                <span className="font-semibold">SEO Score:</span> {article.seo_score}
              </div>
            )}
          </div>
        </div>

        {/* Featured Image */}
        {article.featured_image && (
          <div className="mb-8 rounded-lg overflow-hidden bg-muted aspect-video flex items-center justify-center">
            <span className="text-muted-foreground">
              {article.featured_image.includes('placeholder') ? '📰 Article Image' : '📰'}
            </span>
          </div>
        )}

        {/* Article Content */}
        <div className="prose prose-invert prose-lg max-w-none mb-12 leading-relaxed">
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            components={{
              h1: ({...props}) => <h1 className="text-3xl font-bold mt-8 mb-4" {...props} />,
              h2: ({...props}) => <h2 className="text-2xl font-bold mt-6 mb-3" {...props} />,
              h3: ({...props}) => <h3 className="text-xl font-semibold mt-4 mb-2" {...props} />,
              p: ({...props}) => <p className="mb-4 text-base leading-relaxed" {...props} />,
              ul: ({...props}) => <ul className="list-disc list-inside mb-4 space-y-2" {...props} />,
              ol: ({...props}) => <ol className="list-decimal list-inside mb-4 space-y-2" {...props} />,
              li: ({...props}) => <li className="text-base" {...props} />,
              strong: ({...props}) => <strong className="font-semibold text-cyan-400" {...props} />,
              a: ({...props}) => <a className="text-cyan-400 hover:text-cyan-300 underline" {...props} />,
            }}
          >
            {article.content || ''}
          </ReactMarkdown>
        </div>

        {/* Article Footer */}
        <div className="border-t border-border pt-8">
          <div className="flex items-center justify-between">
            <Link href="/">
              <Button variant="outline" className="border-cyan-500/50 text-cyan-400 hover:bg-cyan-500/20">
                ← Back to Home
              </Button>
            </Link>
            <div className="text-sm text-muted-foreground">
              Article ID: {article.id.slice(0, 8)}
            </div>
          </div>
        </div>
      </article>

      {/* Related Articles Section */}
      <section className="container mx-auto px-4 py-12 max-w-4xl">
        <Card className="bg-gradient-to-r from-cyan-500/10 to-blue-500/10 border-cyan-500/50">
          <CardHeader>
            <CardTitle className="text-2xl">Stay Updated</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-muted-foreground mb-4">
              Get the latest tech news and articles delivered to your inbox.
            </p>
            <div className="flex gap-4">
              <input
                type="email"
                placeholder="your@email.com"
                className="px-4 py-2 bg-background border border-input rounded-lg focus:outline-none focus:border-cyan-500 flex-1"
              />
              <Button className="bg-cyan-500 hover:bg-cyan-600 text-white">
                Subscribe
              </Button>
            </div>
          </CardContent>
        </Card>
      </section>

      {/* Footer */}
      <footer className="border-t border-border mt-16">
        <div className="container mx-auto px-4 py-8 text-center text-sm text-muted-foreground">
          © 2025 AI Tech Newsroom. All rights reserved. Powered by Azure OpenAI.
        </div>
      </footer>
    </div>
  );
}
