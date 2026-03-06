import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

export const dynamic = "force-dynamic";

type ArticleSummary = {
  id: string;
  title: string;
  excerpt: string;
  category: string;
  slug: string;
  word_count?: number | null;
  published_at?: string | null;
};

// Fetch all articles
async function getArticles(): Promise<ArticleSummary[]> {
  try {
    const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://backend:8000';
    const res = await fetch(`${apiUrl}/api/articles/`, {
      next: { revalidate: 60 },
      cache: 'no-store',
    });

    if (!res.ok) {
      console.error('Failed to fetch articles:', res.status);
      return [];
    }

    const articles = await res.json();
    return articles;
  } catch (error) {
    console.error('Error fetching articles:', error);
    return [];
  }
}

// Calculate read time
function calculateReadTime(wordCount: number) {
  const wordsPerMinute = 200;
  const minutes = Math.ceil(wordCount / wordsPerMinute);
  return `${minutes} min read`;
}

function formatPublishedDate(publishedAt?: string | null) {
  return publishedAt ? new Date(publishedAt).toLocaleDateString() : "Draft";
}

export default async function ArticlesPage() {
  const articles = await getArticles();

  return (
    <div className="min-h-screen bg-gradient-to-b from-background to-background/95 text-foreground">
      {/* Header */}
      <header className="border-b border-border backdrop-blur-sm sticky top-0 z-50 bg-background/80">
        <div className="container mx-auto px-4 py-4 flex items-center justify-between">
          <Link href="/" className="text-2xl font-bold bg-gradient-to-r from-cyan-400 to-blue-500 bg-clip-text text-transparent">
            AI Tech Newsroom
          </Link>
          <nav className="flex items-center gap-6">
            <Link href="/" className="hover:text-cyan-400 transition-colors">
              Home
            </Link>
            <Link href="/articles" className="text-cyan-400">
              Articles
            </Link>
          </nav>
        </div>
      </header>

      {/* Page Header */}
      <section className="container mx-auto px-4 py-16">
        <div className="text-center max-w-3xl mx-auto">
          <h1 className="text-5xl md:text-6xl font-bold mb-6 bg-gradient-to-r from-foreground to-muted-foreground bg-clip-text text-transparent">
            All Articles
          </h1>
          <p className="text-xl text-muted-foreground mb-8">
            Browse our complete collection of AI-powered tech journalism
          </p>
        </div>
      </section>

      {/* Articles Grid */}
      <section className="container mx-auto px-4 py-12">
        {articles.length === 0 ? (
          <div className="text-center py-12">
            <p className="text-muted-foreground text-lg mb-4">
              No articles published yet. Check back soon!
            </p>
            <Link href="/">
              <Button className="bg-cyan-500 hover:bg-cyan-600 text-white">
                Go to Homepage
              </Button>
            </Link>
          </div>
        ) : (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {articles.map((article) => (
              <Link key={article.id} href={`/articles/${article.slug}`}>
                <Card className="bg-card/50 border-border hover:border-cyan-500/50 transition-all group cursor-pointer h-full">
                  <CardHeader>
                    <div className="flex items-center gap-2 mb-2">
                      <Badge variant="secondary" className="bg-cyan-500/20 text-cyan-400">
                        {article.category}
                      </Badge>
                      <span className="text-sm text-muted-foreground">
                        {calculateReadTime(article.word_count || 50)}
                      </span>
                    </div>
                    <CardTitle className="group-hover:text-cyan-400 transition-colors">
                      {article.title}
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <CardDescription>
                      {article.excerpt}
                    </CardDescription>
                    <div className="mt-4 flex items-center justify-between">
                      <Button variant="link" className="p-0 text-cyan-400 hover:text-cyan-300">
                        Read More →
                      </Button>
                      <span className="text-xs text-muted-foreground">
                        {formatPublishedDate(article.published_at)}
                      </span>
                    </div>
                  </CardContent>
                </Card>
              </Link>
            ))}
          </div>
        )}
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
