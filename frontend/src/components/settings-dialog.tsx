import { useState, useEffect } from 'react';
import { settingsApi, Settings } from '@/lib/api';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { useToast } from '@/hooks/use-toast';
import { X, Plus, Save, Loader2, Tag, Brain, FolderOpen } from 'lucide-react';

interface SettingsDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function SettingsDialog({ open, onOpenChange }: SettingsDialogProps) {
  const [settings, setSettings] = useState<Settings | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [newCategory, setNewCategory] = useState('');
  const [newKeyword, setNewKeyword] = useState('');
  const { toast } = useToast();

  useEffect(() => {
    if (open) {
      setIsLoading(true);
      settingsApi.get().then((data) => {
        setSettings(data);
        setIsLoading(false);
      });
    }
  }, [open]);

  const saveField = async (key: keyof Settings, value: unknown) => {
    setIsSaving(true);
    await settingsApi.update(key, value);
    toast({ title: '保存成功' });
    setIsSaving(false);
  };

  const addCategory = () => {
    if (!newCategory.trim() || !settings) return;
    const updated = [...settings.arxiv_categories, newCategory.trim()];
    setSettings({ ...settings, arxiv_categories: updated });
    setNewCategory('');
  };

  const removeCategory = (cat: string) => {
    if (!settings) return;
    const updated = settings.arxiv_categories.filter((c) => c !== cat);
    setSettings({ ...settings, arxiv_categories: updated });
  };

  const addKeyword = () => {
    if (!newKeyword.trim() || !settings) return;
    const updated = [...settings.filter_keywords, newKeyword.trim()];
    setSettings({ ...settings, filter_keywords: updated });
    setNewKeyword('');
  };

  const removeKeyword = (kw: string) => {
    if (!settings) return;
    const updated = settings.filter_keywords.filter((k) => k !== kw);
    setSettings({ ...settings, filter_keywords: updated });
  };

  if (!settings) {
    return (
      <Dialog open={open} onOpenChange={onOpenChange}>
        <DialogContent className="sm:max-w-xl">
          <div className="flex items-center justify-center py-12">
            <Loader2 className="w-6 h-6 animate-spin text-gray-400" />
          </div>
        </DialogContent>
      </Dialog>
    );
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-2xl max-h-[85vh] overflow-y-auto bg-white border-gray-200">
        <DialogHeader className="pb-4 border-b border-gray-100">
          <DialogTitle className="text-xl font-semibold text-gray-900">设置</DialogTitle>
          <DialogDescription className="text-gray-500">
            配置 ArXiv 采集和 AI 审计参数
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-8 py-6">
          {/* ArXiv Categories */}
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <div className="p-2 rounded-lg bg-blue-50">
                  <FolderOpen className="w-4 h-4 text-blue-600" />
                </div>
                <div>
                  <h3 className="text-sm font-medium text-gray-900">ArXiv 分类</h3>
                  <p className="text-xs text-gray-500">选择要监控的论文分类</p>
                </div>
              </div>
              <Button
                size="sm"
                onClick={() => saveField('arxiv_categories', settings.arxiv_categories)}
                disabled={isSaving}
                className="bg-gray-900 hover:bg-gray-800 text-white rounded-lg"
              >
                <Save className="w-3.5 h-3.5 mr-1.5" />
                保存
              </Button>
            </div>
            <div className="flex flex-wrap gap-2">
              {settings.arxiv_categories.map((cat) => (
                <span 
                  key={cat} 
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-gray-100 text-gray-700 rounded-lg text-sm font-medium group"
                >
                  {cat}
                  <button
                    onClick={() => removeCategory(cat)}
                    className="p-0.5 rounded hover:bg-gray-200 text-gray-400 hover:text-gray-600 transition-colors"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </span>
              ))}
            </div>
            <div className="flex gap-2">
              <Input
                placeholder="如 cs.CV, cs.LG"
                value={newCategory}
                onChange={(e) => setNewCategory(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), addCategory())}
                className="flex-1 h-10 bg-gray-50 border-gray-200 rounded-lg focus:bg-white"
              />
              <Button 
                size="sm" 
                variant="outline" 
                onClick={addCategory}
                className="h-10 px-4 border-gray-200 hover:bg-gray-50 rounded-lg"
              >
                <Plus className="w-4 h-4" />
              </Button>
            </div>
          </div>

          {/* Keywords */}
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <div className="p-2 rounded-lg bg-purple-50">
                  <Tag className="w-4 h-4 text-purple-600" />
                </div>
                <div>
                  <h3 className="text-sm font-medium text-gray-900">关键词过滤</h3>
                  <p className="text-xs text-gray-500">设置感兴趣的研究关键词</p>
                </div>
              </div>
              <Button
                size="sm"
                onClick={() => saveField('filter_keywords', settings.filter_keywords)}
                disabled={isSaving}
                className="bg-gray-900 hover:bg-gray-800 text-white rounded-lg"
              >
                <Save className="w-3.5 h-3.5 mr-1.5" />
                保存
              </Button>
            </div>
            <div className="flex flex-wrap gap-2">
              {settings.filter_keywords.map((kw) => (
                <span 
                  key={kw} 
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-gray-100 text-gray-700 rounded-lg text-sm font-medium"
                >
                  {kw}
                  <button
                    onClick={() => removeKeyword(kw)}
                    className="p-0.5 rounded hover:bg-gray-200 text-gray-400 hover:text-gray-600 transition-colors"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </span>
              ))}
            </div>
            <div className="flex gap-2">
              <Input
                placeholder="如 diffusion, transformer"
                value={newKeyword}
                onChange={(e) => setNewKeyword(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), addKeyword())}
                className="flex-1 h-10 bg-gray-50 border-gray-200 rounded-lg focus:bg-white"
              />
              <Button 
                size="sm" 
                variant="outline" 
                onClick={addKeyword}
                className="h-10 px-4 border-gray-200 hover:bg-gray-50 rounded-lg"
              >
                <Plus className="w-4 h-4" />
              </Button>
            </div>
          </div>

          {/* AI Prompt Context */}
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <div className="p-2 rounded-lg bg-emerald-50">
                  <Brain className="w-4 h-4 text-emerald-600" />
                </div>
                <div>
                  <h3 className="text-sm font-medium text-gray-900">AI 审计上下文</h3>
                  <p className="text-xs text-gray-500">描述你的研究方向，提升 AI 判断准确性</p>
                </div>
              </div>
              <Button
                size="sm"
                onClick={() => saveField('ai_prompt_context', settings.ai_prompt_context)}
                disabled={isSaving}
                className="bg-gray-900 hover:bg-gray-800 text-white rounded-lg"
              >
                <Save className="w-3.5 h-3.5 mr-1.5" />
                保存
              </Button>
            </div>
            <Textarea
              placeholder="例如：我的研究方向是计算机视觉和生成模型，特别关注 3D 内容生成、扩散模型、神经辐射场等领域..."
              value={settings.ai_prompt_context}
              onChange={(e) => setSettings({ ...settings, ai_prompt_context: e.target.value })}
              rows={4}
              className="bg-gray-50 border-gray-200 rounded-xl focus:bg-white resize-none"
            />
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}
