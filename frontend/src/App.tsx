import { useState, useEffect, useCallback } from 'react';
import { papersApi, Paper } from '@/lib/api';
import { SubmitForm } from '@/components/submit-form';
import { PaperList } from '@/components/paper-list';
import { PaperDetail } from '@/components/paper-detail';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Toaster } from '@/components/ui/toaster';
import { useToast } from '@/hooks/use-toast';
import { Settings, Search, RefreshCw, Sparkles } from 'lucide-react';
import { SettingsDialog } from '@/components/settings-dialog';

function App() {
  const [papers, setPapers] = useState<Paper[]>([]);
  const [total, setTotal] = useState(0);
  const [isLoading, setIsLoading] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [sortBy, setSortBy] = useState('relevance_score');
  const [selectedTag, setSelectedTag] = useState<string | null>(null);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [detailPaper, setDetailPaper] = useState<Paper | null>(null);
  const [detailOpen, setDetailOpen] = useState(false);
  const { toast } = useToast();

  const allTags = Array.from(new Set(papers.flatMap((p) => p.tags || [])));

  const loadPapers = useCallback(async () => {
    setIsLoading(true);
    const result = await papersApi.list({
      page_size: 100,
      sort_by: sortBy,
      tag: selectedTag || undefined,
      search: searchQuery || undefined,
    });
    setPapers(result.items);
    setTotal(result.total);
    setIsLoading(false);
  }, [sortBy, selectedTag, searchQuery]);

  useEffect(() => {
    loadPapers();
  }, [loadPapers]);

  const handleSubmitSuccess = (paper: Paper) => {
    toast({
      title: '添加成功',
      description: `"${paper.title.slice(0, 40)}..." 已添加到库中`,
    });
    loadPapers();
  };

  const handleDelete = async (id: number) => {
    await papersApi.delete(id);
    toast({ title: '已删除', description: '论文已从库中移除' });
    loadPapers();
  };

  const handleReAudit = async (id: number) => {
    toast({ title: '正在审计...', description: '请稍候' });
    await papersApi.reAudit(id);
    toast({ title: '审计完成', description: '论文信息已更新' });
    loadPapers();
  };

  const handleViewDetail = (paper: Paper) => {
    setDetailPaper(paper);
    setDetailOpen(true);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 via-white to-gray-100">
      {/* Decorative elements */}
      <div className="fixed inset-0 -z-10 overflow-hidden pointer-events-none">
        <div className="absolute -top-40 -right-40 w-80 h-80 bg-gradient-to-br from-gray-200/40 to-gray-300/20 rounded-full blur-3xl" />
        <div className="absolute top-1/2 -left-40 w-96 h-96 bg-gradient-to-tr from-gray-100/60 to-gray-200/30 rounded-full blur-3xl" />
        <div className="absolute -bottom-40 right-1/3 w-72 h-72 bg-gradient-to-tl from-gray-200/30 to-transparent rounded-full blur-3xl" />
      </div>

      {/* Header */}
      <header className="sticky top-0 z-50 glass border-b border-gray-200/60">
        <div className="max-w-7xl mx-auto px-6 py-5">
          <div className="flex items-center justify-between mb-5">
            <div className="flex items-center gap-3">
              <div className="flex items-center justify-center w-10 h-10 rounded-xl bg-gradient-to-br from-gray-900 to-gray-700 shadow-lg shadow-gray-900/20">
                <Sparkles className="w-5 h-5 text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold tracking-tight text-gray-900">PaperFlow</h1>
                <p className="text-xs text-gray-500">AI-Powered Paper Discovery</p>
              </div>
              <Badge variant="secondary" className="ml-2 bg-gray-100 text-gray-600 border-0 font-medium">
                {total} papers
              </Badge>
            </div>
            <div className="flex items-center gap-2">
              <Button
                variant="ghost"
                size="sm"
                onClick={loadPapers}
                disabled={isLoading}
                className="text-gray-600 hover:text-gray-900 hover:bg-gray-100"
              >
                <RefreshCw className={`w-4 h-4 mr-2 ${isLoading ? 'animate-spin' : ''}`} />
                刷新
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setSettingsOpen(true)}
                className="text-gray-600 hover:text-gray-900 hover:bg-gray-100"
              >
                <Settings className="w-4 h-4 mr-2" />
                设置
              </Button>
            </div>
          </div>

          <SubmitForm onSuccess={handleSubmitSuccess} />
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-6 py-8">
        {/* Filters */}
        <div className="flex flex-wrap items-center gap-4 mb-8">
          <div className="relative flex-1 min-w-[240px] max-w-md group">
            <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400 group-focus-within:text-gray-600 transition-colors" />
            <Input
              placeholder="搜索论文..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-11 h-11 bg-white/80 border-gray-200 rounded-xl shadow-sm focus:bg-white focus:shadow-md transition-all"
            />
          </div>

          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            className="h-11 px-4 rounded-xl border border-gray-200 bg-white/80 text-sm text-gray-700 shadow-sm hover:bg-white focus:bg-white focus:ring-2 focus:ring-gray-900/10 focus:outline-none transition-all cursor-pointer"
          >
            <option value="relevance_score">按相关性</option>
            <option value="published_at">按发布时间</option>
            <option value="created_at">按入库时间</option>
          </select>

          {allTags.length > 0 && (
            <div className="flex flex-wrap gap-2">
              <button
                onClick={() => setSelectedTag(null)}
                className={`px-3 py-1.5 text-sm rounded-full transition-all ${
                  selectedTag === null
                    ? 'bg-gray-900 text-white shadow-md'
                    : 'bg-white/80 text-gray-600 hover:bg-white hover:shadow-sm border border-gray-200'
                }`}
              >
                全部
              </button>
              {allTags.slice(0, 6).map((tag) => (
                <button
                  key={tag}
                  onClick={() => setSelectedTag(tag === selectedTag ? null : tag)}
                  className={`px-3 py-1.5 text-sm rounded-full transition-all ${
                    selectedTag === tag
                      ? 'bg-gray-900 text-white shadow-md'
                      : 'bg-white/80 text-gray-600 hover:bg-white hover:shadow-sm border border-gray-200'
                  }`}
                >
                  {tag}
                </button>
              ))}
            </div>
          )}
        </div>

        <PaperList 
          papers={papers} 
          onDelete={handleDelete} 
          onReAudit={handleReAudit} 
          onViewDetail={handleViewDetail}
        />
      </main>

      <SettingsDialog open={settingsOpen} onOpenChange={setSettingsOpen} />
      <PaperDetail paper={detailPaper} open={detailOpen} onOpenChange={setDetailOpen} />
      <Toaster />
    </div>
  );
}

export default App;
