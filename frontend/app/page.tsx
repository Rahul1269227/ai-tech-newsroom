import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ThemeToggle } from "@/components/theme-toggle";

export const dynamic = "force-dynamic";

type ArticleSummary = {
  id: string;
  title: string;
  excerpt: string;
  category: string;
  slug: string;
  featured_image?: string | null;
  word_count?: number | null;
};

// Fetch articles from the backend API
async function getArticles(): Promise<ArticleSummary[]> {
  try {
    // Use internal Docker network URL when running server-side (inside container)
    // Use localhost when running in browser or local dev
    const isServer = typeof window === 'undefined';
    const apiUrl = isServer
      ? (process.env.NEXT_PUBLIC_API_URL || 'http://backend:8000')
      : 'http://localhost:8000';

    const res = await fetch(`${apiUrl}/api/articles/`, {
      next: { revalidate: 60 }, // Revalidate every 60 seconds
      cache: 'no-store', // Always fetch fresh data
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

// Calculate read time based on word count
function calculateReadTime(wordCount: number) {
  const wordsPerMinute = 200;
  const minutes = Math.ceil(wordCount / wordsPerMinute);
  return `${minutes} min read`;
}

export default async function Home() {
  // Fetch real articles from the API
  const articles = await getArticles();

  // Take only the first 3 articles for featured section
  const featuredArticles = articles.slice(0, 3).map((article) => ({
    id: article.id,
    title: article.title,
    excerpt: article.excerpt,
    category: article.category,
    slug: article.slug,
    image: article.featured_image,
    readTime: calculateReadTime(article.word_count || 50),
  }));

  return (
    <div className="min-h-screen bg-gradient-to-b from-background to-background/95 text-foreground">
      {/* Header */}
      <header className="border-b border-border backdrop-blur-sm sticky top-0 z-50 bg-background/80">
        <div className="container mx-auto px-4 py-4 flex items-center justify-between">
          <Link href="/" className="text-2xl font-bold bg-gradient-to-r from-cyan-400 to-blue-500 bg-clip-text text-transparent">
            AI Tech Newsroom
          </Link>

          <nav className="hidden md:flex gap-6">
            <Link href="/category/ai" className="hover:text-cyan-400 transition-colors">AI</Link>
            <Link href="/category/mobile" className="hover:text-cyan-400 transition-colors">Mobile</Link>
            <Link href="/category/software" className="hover:text-cyan-400 transition-colors">Software</Link>
            <Link href="/category/cloud" className="hover:text-cyan-400 transition-colors">Cloud</Link>
            <Link href="/category/hardware" className="hover:text-cyan-400 transition-colors">Hardware</Link>
          </nav>

          <div className="flex items-center gap-4">
            <ThemeToggle />
            <Button variant="outline" className="bg-cyan-500/10 border-cyan-500/50 text-cyan-400 hover:bg-cyan-500/20">
              Subscribe
            </Button>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="container mx-auto px-4 py-16">
        <div className="text-center max-w-3xl mx-auto">
          <Badge className="mb-4 bg-cyan-500/20 text-cyan-400 border-cyan-500/50">
            🤖 AI-Powered Tech Journalism
          </Badge>
          <h1 className="text-5xl md:text-6xl font-bold mb-6 bg-gradient-to-r from-foreground to-muted-foreground bg-clip-text text-transparent">
            Stay Ahead in Tech
          </h1>
          <p className="text-xl text-muted-foreground mb-8">
            Daily curated tech news, product reviews, and in-depth analysis powered by AI.
            Never miss the latest trends in AI, mobile, and software development.
          </p>
          <div className="flex gap-4 justify-center">
            <Button size="lg" className="bg-cyan-500 hover:bg-cyan-600 text-white">
              Explore Articles
            </Button>
            <Button size="lg" variant="outline">
              Learn More
            </Button>
          </div>
        </div>
      </section>

      {/* Trending Articles */}
      <section className="container mx-auto px-4 py-12">
        <div className="flex items-center justify-between mb-8">
          <h2 className="text-3xl font-bold">🔥 Trending Now</h2>
          <Link href="/articles" className="text-cyan-400 hover:text-cyan-300 transition-colors">
            View All →
          </Link>
        </div>

        {featuredArticles.length === 0 ? (
          <div className="text-center py-12">
            <p className="text-muted-foreground text-lg mb-4">
              No articles published yet. Check back soon!
            </p>
            <p className="text-sm text-muted-foreground">
              Our AI agents are working on generating fresh content for you.
            </p>
          </div>
        ) : (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {featuredArticles.map((article) => (
              <Link key={article.id} href={`/articles/${article.slug}`}>
                <Card className="bg-card/50 border-border hover:border-cyan-500/50 transition-all group cursor-pointer h-full">
                  <CardHeader>
                    <div className="flex items-center gap-2 mb-2">
                      <Badge variant="secondary" className="bg-cyan-500/20 text-cyan-400">
                        {article.category}
                      </Badge>
                      <span className="text-sm text-muted-foreground">{article.readTime}</span>
                    </div>
                    <CardTitle className="group-hover:text-cyan-400 transition-colors">
                      {article.title}
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <CardDescription>
                      {article.excerpt}
                    </CardDescription>
                    <Button variant="link" className="mt-4 p-0 text-cyan-400 hover:text-cyan-300">
                      Read More →
                    </Button>
                  </CardContent>
                </Card>
              </Link>
            ))}
          </div>
        )}
      </section>

      {/* Categories */}
      <section className="container mx-auto px-4 py-12">
        <h2 className="text-3xl font-bold mb-8">📂 Browse by Category</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-4">
          {['AI', 'Mobile', 'Software', 'Cloud', 'Security', 'Hardware', 'Startups'].map((category) => (
            <Link
              key={category}
              href={`/category/${category.toLowerCase()}`}
              className="p-6 bg-card/50 border border-border rounded-lg hover:border-cyan-500/50 hover:bg-muted transition-all text-center"
            >
              <div className="text-2xl mb-2">
                {category === 'AI' && '🤖'}
                {category === 'Mobile' && '📱'}
                {category === 'Software' && '💻'}
                {category === 'Cloud' && '☁️'}
                {category === 'Security' && '🔒'}
                {category === 'Hardware' && '⚙️'}
                {category === 'Startups' && '🚀'}
              </div>
              <div className="font-semibold">{category}</div>
            </Link>
          ))}
        </div>
      </section>

      {/* Newsletter */}
      <section className="container mx-auto px-4 py-16">
        <Card className="bg-gradient-to-r from-cyan-500/10 to-blue-500/10 border-cyan-500/50">
          <CardHeader className="text-center">
            <CardTitle className="text-3xl mb-2">📬 Subscribe to Our Newsletter</CardTitle>
            <CardDescription className="text-lg">
              Get the latest tech news delivered to your inbox every morning
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col sm:flex-row gap-4 justify-center">
            <input
              type="email"
              placeholder="your@email.com"
              className="px-4 py-2 bg-background border border-input rounded-lg focus:outline-none focus:border-cyan-500 w-full sm:w-96"
            />
            <Button className="bg-cyan-500 hover:bg-cyan-600 text-white">
              Subscribe
            </Button>
          </CardContent>
        </Card>
      </section>

      {/* Footer */}
      <footer className="border-t border-border mt-16">
        <div className="container mx-auto px-4 py-8">
          <div className="grid md:grid-cols-4 gap-8">
            <div>
              <h3 className="font-bold text-lg mb-4 text-cyan-400">AI Tech Newsroom</h3>
              <p className="text-muted-foreground text-sm">
                Your daily source for tech news, powered by AI.
              </p>
            </div>
            <div>
              <h4 className="font-semibold mb-4">Categories</h4>
              <ul className="space-y-2 text-sm text-muted-foreground">
                <li><Link href="/category/ai" className="hover:text-cyan-400">AI</Link></li>
                <li><Link href="/category/mobile" className="hover:text-cyan-400">Mobile</Link></li>
                <li><Link href="/category/software" className="hover:text-cyan-400">Software</Link></li>
              </ul>
            </div>
            <div>
              <h4 className="font-semibold mb-4">Company</h4>
              <ul className="space-y-2 text-sm text-muted-foreground">
                <li><Link href="/about" className="hover:text-cyan-400">About</Link></li>
                <li><Link href="/contact" className="hover:text-cyan-400">Contact</Link></li>
                <li><Link href="/privacy" className="hover:text-cyan-400">Privacy</Link></li>
              </ul>
            </div>
            <div>
              <h4 className="font-semibold mb-4">Connect</h4>
              <ul className="space-y-2 text-sm text-muted-foreground">
                <li><a href="#" className="hover:text-cyan-400">Twitter</a></li>
                <li><a href="#" className="hover:text-cyan-400">LinkedIn</a></li>
                <li><a href="#" className="hover:text-cyan-400">GitHub</a></li>
              </ul>
            </div>
          </div>
          <div className="border-t border-border mt-8 pt-8 text-center text-sm text-muted-foreground">
            © 2025 AI Tech Newsroom. All rights reserved. Powered by Azure OpenAI.
          </div>
        </div>
      </footer>
    </div>
  );
}
