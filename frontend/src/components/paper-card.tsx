import { Paper } from '@/lib/api';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  ExternalLink,
  Github,
  Globe,
  Trash2,
  RefreshCw,
  ChevronRight,
} from 'lucide-react';

interface PaperCardProps {
  paper: Paper;
  onDelete: (id: number) => void;
  onReAudit: (id: number) => void;
  onViewDetail: (paper: Paper) => void;
}

export function PaperCard({ paper, onDelete, onReAudit, onViewDetail }: PaperCardProps) {
  // 使用新的 ai_score 或回退到旧的 relevance_score
  const aiScore = paper.ai_score || (paper.relevance_score ? paper.relevance_score * 100 : 0);
  
  // 通过颜色区分评分，不显示数字
  const getScoreStyles = (score: number) => {
    if (score >= 80) return { 
      bg: 'bg-gradient-to-r from-emerald-500 to-emerald-400', 
      indicator: 'bg-emerald-500',
      glow: 'shadow-emerald-500/30'
    };
    if (score >= 60) return { 
      bg: 'bg-gradient-to-r from-amber-500 to-amber-400', 
      indicator: 'bg-amber-500',
      glow: 'shadow-amber-500/30'
    };
    if (score >= 40) return { 
      bg: 'bg-gradient-to-r from-gray-500 to-gray-400', 
      indicator: 'bg-gray-500',
      glow: 'shadow-gray-500/20'
    };
    return { 
      bg: 'bg-gradient-to-r from-gray-300 to-gray-200', 
      indicator: 'bg-gray-300',
      glow: ''
    };
  };

  const scoreStyles = getScoreStyles(aiScore);

  const statusConfig = {
    pending: { color: 'bg-amber-400', label: '待审计' },
    completed: { color: 'bg-emerald-400', label: '已完成' },
    failed: { color: 'bg-red-400', label: '失败' },
  }[paper.ai_audit_status];

  // 获取简短的 AI 摘要（从 ai_report 的第一段）
  const getShortSummary = () => {
    if (paper.ai_report) {
      // 尝试提取第一个段落（跳过标题）
      const lines = paper.ai_report.split('\n').filter(l => l.trim() && !l.startsWith('#'));
      if (lines.length > 0) {
        return lines[0].slice(0, 150) + (lines[0].length > 150 ? '...' : '');
      }
    }
    return paper.relevance_reason || '';
  };

  // Demo 链接优先使用 demo_url，其次 project_page_url
  const demoUrl = paper.demo_url || paper.project_page_url;

  return (
    <div 
      className="group relative bg-white rounded-2xl border border-gray-200/60 p-5 hover:shadow-lg hover:shadow-gray-200/50 hover:border-gray-300/60 transition-all duration-300 hover:-translate-y-0.5 cursor-pointer"
      onClick={() => onViewDetail(paper)}
    >
      {/* Score indicator bar */}
      <div className="absolute top-0 left-6 right-6 h-1 rounded-b-full overflow-hidden">
        <div 
          className={`h-full ${scoreStyles.bg} transition-all duration-500 ${scoreStyles.glow} shadow-lg`}
          style={{ width: `${aiScore}%` }}
        />
      </div>

      {/* Status indicator */}
      <div className="absolute top-4 right-4 flex items-center gap-2">
        {aiScore > 0 && (
          <span className="text-xs font-medium text-gray-400">{aiScore.toFixed(0)}</span>
        )}
        <div className={`w-2 h-2 rounded-full ${statusConfig.color}`} title={statusConfig.label} />
      </div>

      {/* Title */}
      <div className="mb-2 mt-2">
        <h3 className="text-base font-semibold text-gray-900 leading-snug pr-12 group-hover:text-gray-700 transition-colors line-clamp-2">
          {paper.title}
          <ChevronRight className="inline-block w-4 h-4 ml-1 opacity-0 group-hover:opacity-50 transition-opacity" />
        </h3>
      </div>

      {/* Authors */}
      <p className="text-sm text-gray-500 mb-3 line-clamp-1">
        {paper.authors.slice(0, 3).join(', ')}
        {paper.authors.length > 3 && <span className="text-gray-400"> +{paper.authors.length - 3}</span>}
      </p>

      {/* AI Summary - 简短展示 */}
      {getShortSummary() && (
        <p className="text-sm text-gray-500 mb-3 line-clamp-2 leading-relaxed">
          {getShortSummary()}
        </p>
      )}

      {/* Tags */}
      {paper.tags && paper.tags.length > 0 && (
        <div className="flex flex-wrap gap-1.5 mb-3">
          {paper.tags.slice(0, 3).map((tag) => (
            <span
              key={tag}
              className="px-2.5 py-1 text-xs font-medium text-gray-600 bg-gray-100 rounded-lg"
            >
              {tag}
            </span>
          ))}
          {paper.tags.length > 3 && (
            <span className="px-2.5 py-1 text-xs text-gray-400">+{paper.tags.length - 3}</span>
          )}
        </div>
      )}

      {/* Code Assets - 带文字说明 */}
      {paper.code_assets && (paper.code_assets.has_weights || paper.code_assets.has_training_script || paper.code_assets.has_inference_script || paper.code_assets.has_dataset) && (
        <div className="flex flex-wrap gap-2 mb-3">
          {paper.code_assets.has_weights && (
            <span className="inline-flex items-center gap-1 px-2 py-1 text-xs font-medium text-emerald-700 bg-emerald-50 rounded-md border border-emerald-200/50">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
              预训练权重
            </span>
          )}
          {paper.code_assets.has_training_script && (
            <span className="inline-flex items-center gap-1 px-2 py-1 text-xs font-medium text-blue-700 bg-blue-50 rounded-md border border-blue-200/50">
              <span className="w-1.5 h-1.5 rounded-full bg-blue-500" />
              训练脚本
            </span>
          )}
          {paper.code_assets.has_inference_script && (
            <span className="inline-flex items-center gap-1 px-2 py-1 text-xs font-medium text-purple-700 bg-purple-50 rounded-md border border-purple-200/50">
              <span className="w-1.5 h-1.5 rounded-full bg-purple-500" />
              推理脚本
            </span>
          )}
          {paper.code_assets.has_dataset && (
            <span className="inline-flex items-center gap-1 px-2 py-1 text-xs font-medium text-orange-700 bg-orange-50 rounded-md border border-orange-200/50">
              <span className="w-1.5 h-1.5 rounded-full bg-orange-500" />
              数据集
            </span>
          )}
          {paper.code_assets.framework && paper.code_assets.framework !== 'unknown' && (
            <Badge variant="outline" className="text-xs border-gray-300 text-gray-600 bg-white">
              {paper.code_assets.framework}
            </Badge>
          )}
        </div>
      )}

      {/* Actions */}
      <div className="flex items-center gap-2 pt-3 border-t border-gray-100" onClick={(e) => e.stopPropagation()}>
        <Button 
          variant="ghost" 
          size="sm" 
          asChild 
          className="h-8 px-3 text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg"
        >
          <a href={paper.arxiv_url} target="_blank" rel="noopener noreferrer">
            <ExternalLink className="w-3.5 h-3.5 mr-1.5" />
            Paper
          </a>
        </Button>

        {paper.github_url && (
          <Button 
            variant="ghost" 
            size="sm" 
            asChild 
            className="h-8 px-3 text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg"
          >
            <a href={paper.github_url} target="_blank" rel="noopener noreferrer">
              <Github className="w-3.5 h-3.5 mr-1.5" />
              Code
            </a>
          </Button>
        )}

        {paper.huggingface_url && (
          <Button 
            variant="ghost" 
            size="sm" 
            asChild 
            className="h-8 px-3 text-gray-600 hover:text-gray-900 hover:bg-yellow-50 rounded-lg"
          >
            <a href={paper.huggingface_url} target="_blank" rel="noopener noreferrer">
              🤗
            </a>
          </Button>
        )}

        {demoUrl && (
          <Button 
            variant="ghost" 
            size="sm" 
            asChild 
            className="h-8 px-3 text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg"
          >
            <a href={demoUrl} target="_blank" rel="noopener noreferrer">
              <Globe className="w-3.5 h-3.5 mr-1.5" />
              Demo
            </a>
          </Button>
        )}

        <div className="flex-1" />

        <Button
          variant="ghost"
          size="sm"
          className="h-8 w-8 p-0 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg opacity-0 group-hover:opacity-100 transition-opacity"
          onClick={() => onReAudit(paper.id)}
          title="重新审计"
        >
          <RefreshCw className="w-3.5 h-3.5" />
        </Button>

        <Button
          variant="ghost"
          size="sm"
          className="h-8 w-8 p-0 text-gray-400 hover:text-red-500 hover:bg-red-50 rounded-lg opacity-0 group-hover:opacity-100 transition-opacity"
          onClick={() => onDelete(paper.id)}
          title="删除"
        >
          <Trash2 className="w-3.5 h-3.5" />
        </Button>
      </div>

      {/* Date */}
      <div className="mt-3 text-xs text-gray-400">
        {new Date(paper.published_at).toLocaleDateString('zh-CN', { 
          year: 'numeric', 
          month: 'short', 
          day: 'numeric' 
        })}
      </div>
    </div>
  );
}
