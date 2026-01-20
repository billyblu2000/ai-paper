import { Paper } from '@/lib/api';
import { PaperCard } from './paper-card';
import { FileText } from 'lucide-react';

interface PaperListProps {
  papers: Paper[];
  onDelete: (id: number) => void;
  onReAudit: (id: number) => void;
  onViewDetail: (paper: Paper) => void;
}

export function PaperList({ papers, onDelete, onReAudit, onViewDetail }: PaperListProps) {
  if (papers.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-24">
        <div className="w-16 h-16 rounded-2xl bg-gray-100 flex items-center justify-center mb-6">
          <FileText className="w-8 h-8 text-gray-400" />
        </div>
        <p className="text-lg font-medium text-gray-900 mb-2">还没有论文</p>
        <p className="text-sm text-gray-500">粘贴 ArXiv 链接开始构建你的知识库</p>
      </div>
    );
  }

  return (
    <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
      {papers.map((paper) => (
        <PaperCard
          key={paper.id}
          paper={paper}
          onDelete={onDelete}
          onReAudit={onReAudit}
          onViewDetail={onViewDetail}
        />
      ))}
    </div>
  );
}
