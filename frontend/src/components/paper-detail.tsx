import { Paper } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { ScrollArea } from '@/components/ui/scroll-area';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import {
  ExternalLink,
  Github,
  Globe,
  Calendar,
  User,
  FileText,
  Tag,
  Code,
  X,
  Copy,
  Check,
  Bot,
  Download,
  Play,
} from 'lucide-react';
import { useState } from 'react';
import ReactMarkdown from 'react-markdown';

interface PaperDetailProps {
  paper: Paper | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function PaperDetail({ paper, open, onOpenChange }: PaperDetailProps) {
  const [copied, setCopied] = useState(false);

  if (!paper) return null;

  const aiScore = paper.ai_score || (paper.relevance_score ? paper.relevance_score * 100 : 0);

  const getScoreColor = (score: number) => {
    if (score >= 80) return { text: 'text-emerald-600', bg: 'bg-emerald-50', border: 'border-emerald-200', bar: 'bg-emerald-500' };
    if (score >= 60) return { text: 'text-amber-600', bg: 'bg-amber-50', border: 'border-amber-200', bar: 'bg-amber-500' };
    if (score >= 40) return { text: 'text-gray-600', bg: 'bg-gray-100', border: 'border-gray-200', bar: 'bg-gray-500' };
    return { text: 'text-gray-400', bg: 'bg-gray-50', border: 'border-gray-100', bar: 'bg-gray-300' };
  };

  const scoreColor = getScoreColor(aiScore);

  const handleCopyBibTeX = () => {
    const bibtex = `@article{${paper.arxiv_id},
  title={${paper.title}},
  author={${paper.authors.join(' and ')}},
  journal={arXiv preprint arXiv:${paper.arxiv_id}},
  year={${new Date(paper.published_at).getFullYear()}}
}`;
    navigator.clipboard.writeText(bibtex);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  // 获取 AI 报告或回退到旧字段
  const aiReport = paper.ai_report || paper.relevance_reason || '';

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-4xl max-h-[90vh] p-0 gap-0 overflow-hidden">
        <DialogHeader className="px-6 py-4 border-b border-gray-100 bg-gradient-to-r from-gray-50 to-white">
          <div className="flex items-start justify-between gap-4">
            <div className="flex-1 min-w-0">
              <DialogTitle className="text-xl font-semibold text-gray-900 leading-tight mb-2">
                {paper.title}
              </DialogTitle>
              <div className="flex items-center gap-3 text-sm text-gray-500">
                <span className="flex items-center gap-1">
                  <Calendar className="w-4 h-4" />
                  {new Date(paper.published_at).toLocaleDateString('zh-CN', {
                    year: 'numeric',
                    month: 'long',
                    day: 'numeric',
                  })}
                </span>
                <span className="text-gray-300">•</span>
                <span className="font-mono text-gray-400">arXiv:{paper.arxiv_id}</span>
              </div>
            </div>
            <Button
              variant="ghost"
              size="sm"
              className="h-8 w-8 p-0 text-gray-400 hover:text-gray-600 shrink-0"
              onClick={() => onOpenChange(false)}
            >
              <X className="w-4 h-4" />
            </Button>
          </div>
        </DialogHeader>

        <ScrollArea className="flex-1 max-h-[calc(90vh-180px)]">
          <div className="p-6 space-y-6">
            {/* AI Score Section */}
            {aiScore > 0 && (
              <div className={`p-4 rounded-xl ${scoreColor.bg} border ${scoreColor.border}`}>
                <div className="flex items-center justify-between mb-3">
                  <span className="flex items-center gap-2 text-sm font-medium text-gray-700">
                    <Bot className="w-4 h-4" />
                    AI 综合评分
                  </span>
                  <span className={`text-2xl font-bold ${scoreColor.text}`}>
                    {aiScore.toFixed(0)}
                  </span>
                </div>
                <div className="h-2 bg-white/80 rounded-full overflow-hidden mb-3">
                  <div 
                    className={`h-full ${scoreColor.bar} rounded-full transition-all duration-500`}
                    style={{ width: `${aiScore}%` }}
                  />
                </div>
                <p className="text-xs text-gray-500">
                  综合评估：相关性、创新性、可复现性、工业可用性
                </p>
              </div>
            )}

            {/* AI Report Section */}
            {aiReport && (
              <div>
                <h3 className="flex items-center gap-2 text-sm font-medium text-gray-700 mb-3">
                  <Bot className="w-4 h-4" />
                  AI 分析报告
                </h3>
                <div className="p-4 bg-gray-50 rounded-xl border border-gray-100 prose prose-sm max-w-none prose-headings:text-gray-800 prose-headings:font-semibold prose-p:text-gray-600 prose-li:text-gray-600">
                  <ReactMarkdown>{aiReport}</ReactMarkdown>
                </div>
              </div>
            )}

            {/* Authors Section */}
            <div>
              <h3 className="flex items-center gap-2 text-sm font-medium text-gray-700 mb-3">
                <User className="w-4 h-4" />
                作者
              </h3>
              <div className="flex flex-wrap gap-2">
                {paper.authors.map((author, index) => (
                  <span
                    key={index}
                    className="px-3 py-1.5 text-sm text-gray-700 bg-gray-100 rounded-lg"
                  >
                    {author}
                  </span>
                ))}
              </div>
            </div>

            {/* Abstract Section */}
            <div>
              <h3 className="flex items-center gap-2 text-sm font-medium text-gray-700 mb-3">
                <FileText className="w-4 h-4" />
                摘要
              </h3>
              <div className="p-4 bg-gray-50 rounded-xl border border-gray-100">
                <p className="text-sm text-gray-700 leading-relaxed whitespace-pre-wrap">
                  {paper.summary}
                </p>
              </div>
            </div>

            {/* Tags Section */}
            {paper.tags && paper.tags.length > 0 && (
              <div>
                <h3 className="flex items-center gap-2 text-sm font-medium text-gray-700 mb-3">
                  <Tag className="w-4 h-4" />
                  标签
                </h3>
                <div className="flex flex-wrap gap-2">
                  {paper.tags.map((tag) => (
                    <Badge
                      key={tag}
                      variant="secondary"
                      className="px-3 py-1 text-sm bg-gray-100 text-gray-700 border-0"
                    >
                      {tag}
                    </Badge>
                  ))}
                </div>
              </div>
            )}

            {/* Code Assets Section */}
            {paper.code_assets && (
              <div>
                <h3 className="flex items-center gap-2 text-sm font-medium text-gray-700 mb-3">
                  <Code className="w-4 h-4" />
                  代码资产
                </h3>
                <div className="grid grid-cols-2 gap-3">
                  <div className={`p-4 rounded-xl border ${
                    paper.code_assets.has_weights 
                      ? 'bg-emerald-50 border-emerald-200' 
                      : 'bg-gray-50 border-gray-200'
                  }`}>
                    <div className="flex items-center gap-2 mb-1">
                      <Download className={`w-4 h-4 ${
                        paper.code_assets.has_weights ? 'text-emerald-600' : 'text-gray-400'
                      }`} />
                      <span className={`text-sm font-medium ${
                        paper.code_assets.has_weights ? 'text-emerald-700' : 'text-gray-500'
                      }`}>
                        预训练权重
                      </span>
                    </div>
                    <p className="text-xs text-gray-500">
                      {paper.code_assets.has_weights 
                        ? '提供可下载的预训练模型' 
                        : '未提供预训练权重'
                      }
                    </p>
                  </div>

                  <div className={`p-4 rounded-xl border ${
                    paper.code_assets.has_training_script 
                      ? 'bg-blue-50 border-blue-200' 
                      : 'bg-gray-50 border-gray-200'
                  }`}>
                    <div className="flex items-center gap-2 mb-1">
                      <Code className={`w-4 h-4 ${
                        paper.code_assets.has_training_script ? 'text-blue-600' : 'text-gray-400'
                      }`} />
                      <span className={`text-sm font-medium ${
                        paper.code_assets.has_training_script ? 'text-blue-700' : 'text-gray-500'
                      }`}>
                        训练脚本
                      </span>
                    </div>
                    <p className="text-xs text-gray-500">
                      {paper.code_assets.has_training_script 
                        ? '包含模型训练代码' 
                        : '未提供训练脚本'
                      }
                    </p>
                  </div>

                  <div className={`p-4 rounded-xl border ${
                    paper.code_assets.has_inference_script 
                      ? 'bg-purple-50 border-purple-200' 
                      : 'bg-gray-50 border-gray-200'
                  }`}>
                    <div className="flex items-center gap-2 mb-1">
                      <Play className={`w-4 h-4 ${
                        paper.code_assets.has_inference_script ? 'text-purple-600' : 'text-gray-400'
                      }`} />
                      <span className={`text-sm font-medium ${
                        paper.code_assets.has_inference_script ? 'text-purple-700' : 'text-gray-500'
                      }`}>
                        推理脚本
                      </span>
                    </div>
                    <p className="text-xs text-gray-500">
                      {paper.code_assets.has_inference_script 
                        ? '包含模型推理代码' 
                        : '未提供推理脚本'
                      }
                    </p>
                  </div>

                  <div className={`p-4 rounded-xl border ${
                    paper.code_assets.has_dataset 
                      ? 'bg-orange-50 border-orange-200' 
                      : 'bg-gray-50 border-gray-200'
                  }`}>
                    <div className="flex items-center gap-2 mb-1">
                      <FileText className={`w-4 h-4 ${
                        paper.code_assets.has_dataset ? 'text-orange-600' : 'text-gray-400'
                      }`} />
                      <span className={`text-sm font-medium ${
                        paper.code_assets.has_dataset ? 'text-orange-700' : 'text-gray-500'
                      }`}>
                        数据集
                      </span>
                    </div>
                    <p className="text-xs text-gray-500">
                      {paper.code_assets.has_dataset 
                        ? '提供数据集下载' 
                        : '未提供数据集'
                      }
                    </p>
                  </div>
                </div>

                {/* Framework */}
                {paper.code_assets.framework && paper.code_assets.framework !== 'unknown' && (
                  <div className="mt-3 flex items-center gap-2">
                    <span className="text-sm text-gray-500">框架:</span>
                    <Badge variant="outline" className="bg-white capitalize">
                      {paper.code_assets.framework}
                    </Badge>
                  </div>
                )}
              </div>
            )}

            {/* Links Section */}
            <div>
              <h3 className="text-sm font-medium text-gray-700 mb-3">链接</h3>
              <div className="flex flex-wrap gap-2">
                <Button variant="outline" size="sm" asChild className="h-9">
                  <a href={paper.arxiv_url} target="_blank" rel="noopener noreferrer">
                    <ExternalLink className="w-4 h-4 mr-2" />
                    ArXiv
                  </a>
                </Button>
                <Button variant="outline" size="sm" asChild className="h-9">
                  <a href={paper.pdf_url} target="_blank" rel="noopener noreferrer">
                    <FileText className="w-4 h-4 mr-2" />
                    PDF
                  </a>
                </Button>
                {paper.github_url && (
                  <Button variant="outline" size="sm" asChild className="h-9">
                    <a href={paper.github_url} target="_blank" rel="noopener noreferrer">
                      <Github className="w-4 h-4 mr-2" />
                      GitHub
                    </a>
                  </Button>
                )}
                {paper.huggingface_url && (
                  <Button variant="outline" size="sm" asChild className="h-9 bg-yellow-50 border-yellow-200 hover:bg-yellow-100">
                    <a href={paper.huggingface_url} target="_blank" rel="noopener noreferrer">
                      🤗
                      <span className="ml-2">HuggingFace</span>
                    </a>
                  </Button>
                )}
                {(paper.demo_url || paper.project_page_url) && (
                  <Button variant="outline" size="sm" asChild className="h-9">
                    <a href={paper.demo_url || paper.project_page_url || ''} target="_blank" rel="noopener noreferrer">
                      <Globe className="w-4 h-4 mr-2" />
                      Demo
                    </a>
                  </Button>
                )}
              </div>
            </div>

            {/* Meta Info */}
            <div className="pt-4 border-t border-gray-100">
              <div className="flex flex-wrap gap-4 text-xs text-gray-400">
                <span>入库时间: {new Date(paper.created_at).toLocaleString('zh-CN')}</span>
                <span>更新时间: {new Date(paper.updated_at).toLocaleString('zh-CN')}</span>
                <span>审计状态: {
                  { pending: '待审计', completed: '已完成', failed: '失败' }[paper.ai_audit_status]
                }</span>
                {paper.ai_model && (
                  <span>模型: {paper.ai_model}</span>
                )}
              </div>
            </div>
          </div>
        </ScrollArea>

        {/* Footer Actions */}
        <div className="px-6 py-4 border-t border-gray-100 bg-gray-50 flex items-center justify-between">
          <Button
            variant="ghost"
            size="sm"
            className="text-gray-600"
            onClick={handleCopyBibTeX}
          >
            {copied ? (
              <>
                <Check className="w-4 h-4 mr-2 text-emerald-500" />
                已复制
              </>
            ) : (
              <>
                <Copy className="w-4 h-4 mr-2" />
                复制 BibTeX
              </>
            )}
          </Button>
          <Button
            variant="default"
            size="sm"
            asChild
            className="bg-gray-900 hover:bg-gray-800"
          >
            <a href={paper.pdf_url} target="_blank" rel="noopener noreferrer">
              <FileText className="w-4 h-4 mr-2" />
              阅读论文
            </a>
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
