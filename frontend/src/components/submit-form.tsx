import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { 
  Loader2, 
  Sparkles, 
  Check, 
  FileText, 
  Download, 
  Brain, 
  AlertCircle,
  Link,
  Github,
  Globe,
  Search,
} from 'lucide-react';
import { papersApi, ProgressEvent, CompleteEvent, ErrorEvent, Paper } from '@/lib/api';

interface SubmitFormProps {
  onSuccess: (paper: Paper) => void;
}

const STEPS = [
  { icon: Link, label: '解析链接', description: '解析 ArXiv URL' },
  { icon: Search, label: '检查重复', description: '检查论文是否已存在' },
  { icon: FileText, label: '获取信息', description: '从 ArXiv 获取元数据' },
  { icon: Download, label: '下载 PDF', description: '下载并解析论文全文' },
  { icon: Brain, label: '提取链接', description: 'AI 提取 GitHub/项目链接' },
  { icon: Github, label: '读取代码', description: '获取 GitHub 和项目页面' },
  { icon: Sparkles, label: 'AI 分析', description: '综合分析生成评估' },
];

export function SubmitForm({ onSuccess }: SubmitFormProps) {
  const [url, setUrl] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [currentStep, setCurrentStep] = useState(0);
  const [stepMessage, setStepMessage] = useState('');
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!url.trim() || isLoading) return;

    setIsLoading(true);
    setCurrentStep(0);
    setStepMessage('');
    setError(null);

    const handleProgress = (event: ProgressEvent) => {
      setCurrentStep(event.step);
      setStepMessage(event.message);
    };

    const handleComplete = (event: CompleteEvent) => {
      setIsLoading(false);
      setCurrentStep(0);
      setStepMessage('');
      if (event.paper) {
        onSuccess(event.paper);
      }
      setUrl('');
    };

    const handleError = (event: ErrorEvent) => {
      setIsLoading(false);
      setCurrentStep(0);
      setError(event.message);
      if (event.paper) {
        onSuccess(event.paper);
      }
    };

    papersApi.submitStream(url.trim(), handleProgress, handleComplete, handleError);
  };

  return (
    <div className="space-y-4">
      <form onSubmit={handleSubmit}>
        <div className="flex gap-3">
          <div className="relative flex-1">
            <Input
              type="url"
              placeholder="粘贴 ArXiv 论文链接，开始 AI 智能审计..."
              value={url}
              onChange={(e) => {
                setUrl(e.target.value);
                setError(null);
              }}
              className="h-12 pl-5 pr-4 bg-white border-gray-200 rounded-xl shadow-sm text-gray-900 placeholder:text-gray-400 focus:shadow-md focus:border-gray-300 transition-all"
              disabled={isLoading}
            />
          </div>
          <Button
            type="submit"
            disabled={isLoading || !url.trim()}
            className="h-12 px-6 bg-gray-900 hover:bg-gray-800 text-white rounded-xl shadow-lg shadow-gray-900/20 hover:shadow-xl hover:shadow-gray-900/30 transition-all disabled:opacity-50 disabled:shadow-none"
          >
            {isLoading ? (
              <>
                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                处理中
              </>
            ) : (
              <>
                <Sparkles className="w-4 h-4 mr-2" />
                添加论文
              </>
            )}
          </Button>
        </div>
      </form>

      {/* 进度指示器 */}
      {isLoading && (
        <div className="bg-white rounded-xl border border-gray-200 p-5 shadow-sm animate-in fade-in slide-in-from-top-2 duration-300">
          {/* 步骤进度条 */}
          <div className="flex items-center gap-0.5 mb-4">
            {STEPS.map((step, index) => {
              const StepIcon = step.icon;
              const isActive = index + 1 === currentStep;
              const isCompleted = index + 1 < currentStep;

              return (
                <div key={index} className="flex items-center flex-1">
                  <div className="flex flex-col items-center flex-1">
                    <div
                      className={`
                        flex items-center justify-center w-9 h-9 rounded-full transition-all duration-300
                        ${isCompleted ? 'bg-emerald-100 text-emerald-600' : ''}
                        ${isActive ? 'bg-gray-900 text-white scale-110 shadow-lg shadow-gray-900/30' : ''}
                        ${!isActive && !isCompleted ? 'bg-gray-100 text-gray-400' : ''}
                      `}
                    >
                      {isCompleted ? (
                        <Check className="w-4 h-4" />
                      ) : isActive ? (
                        <Loader2 className="w-4 h-4 animate-spin" />
                      ) : (
                        <StepIcon className="w-4 h-4" />
                      )}
                    </div>
                    <span className={`
                      mt-1.5 text-xs font-medium transition-colors
                      ${isActive ? 'text-gray-900' : ''}
                      ${isCompleted ? 'text-emerald-600' : ''}
                      ${!isActive && !isCompleted ? 'text-gray-400' : ''}
                    `}>
                      {step.label}
                    </span>
                  </div>
                  {index < STEPS.length - 1 && (
                    <div
                      className={`
                        w-full h-0.5 -mt-5 mx-0.5 rounded-full transition-all duration-500
                        ${isCompleted ? 'bg-emerald-400' : 'bg-gray-200'}
                      `}
                    />
                  )}
                </div>
              );
            })}
          </div>

          {/* 当前步骤详情 */}
          <div className="flex items-center gap-3 p-3 bg-gray-50 rounded-lg">
            <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-gray-900 text-white">
              {currentStep > 0 && (() => {
                const CurrentIcon = STEPS[currentStep - 1]?.icon || FileText;
                return <CurrentIcon className="w-4 h-4" />;
              })()}
            </div>
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2">
                <span className="font-medium text-gray-900">
                  {currentStep > 0 && STEPS[currentStep - 1]?.label}
                </span>
                <span className="text-xs text-gray-400">
                  步骤 {currentStep}/{STEPS.length}
                </span>
              </div>
              <p className="text-sm text-gray-600 truncate">{stepMessage}</p>
            </div>
          </div>
        </div>
      )}

      {/* 错误提示 */}
      {error && !isLoading && (
        <div className="flex items-center gap-2 p-3 bg-red-50 text-red-600 rounded-xl text-sm animate-in fade-in slide-in-from-top-2 duration-300">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
    </div>
  );
}
